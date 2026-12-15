#!/usr/bin/env python3
"""
Deterministic, lossless NBT structure template rewriter and verifier for 4U-LOOT-001
(DEC-LOOT-001 Option A: lootr:lootr_chest -> tfc:wood/chest/oak / tfc:chest).

Usage:
  python rewrite_lootr_templates.py --root <kubejs/data> --dry-run [--manifest <path>]
  python rewrite_lootr_templates.py --root <kubejs/data> --apply   [--manifest <path>]
  python rewrite_lootr_templates.py --root <kubejs/data> --verify  [--manifest <path>]
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
import struct
import sys
from collections import Counter
from pathlib import Path
from typing import Any, List, Tuple

TAG_END = 0
TAG_BYTE = 1
TAG_SHORT = 2
TAG_INT = 3
TAG_LONG = 4
TAG_FLOAT = 5
TAG_DOUBLE = 6
TAG_BYTE_ARRAY = 7
TAG_STRING = 8
TAG_LIST = 9
TAG_COMPOUND = 10
TAG_INT_ARRAY = 11
TAG_LONG_ARRAY = 12

TARGET_BLOCK = "tfc:wood/chest/oak"
TARGET_BE_ID = "tfc:chest"


class NbtTag:
    __slots__ = ("tag_type", "value")

    def __init__(self, tag_type: int, value: Any):
        self.tag_type = tag_type
        self.value = value


def _read_exact(buf: io.BytesIO, n: int) -> bytes:
    data = buf.read(n)
    if len(data) != n:
        raise EOFError(f"Unexpected EOF: wanted {n} bytes, got {len(data)}")
    return data


def _read_string(buf: io.BytesIO) -> str:
    (length,) = struct.unpack(">H", _read_exact(buf, 2))
    raw = _read_exact(buf, length)
    return raw.decode("utf-8")


def _write_string(out: io.BytesIO, s: str) -> None:
    raw = s.encode("utf-8")
    out.write(struct.pack(">H", len(raw)))
    out.write(raw)


def _read_payload(buf: io.BytesIO, tag_type: int) -> Any:
    if tag_type == TAG_BYTE:
        return _read_exact(buf, 1)
    if tag_type == TAG_SHORT:
        return _read_exact(buf, 2)
    if tag_type == TAG_INT:
        return struct.unpack(">i", _read_exact(buf, 4))[0]
    if tag_type == TAG_LONG:
        return struct.unpack(">q", _read_exact(buf, 8))[0]
    if tag_type == TAG_FLOAT:
        return _read_exact(buf, 4)
    if tag_type == TAG_DOUBLE:
        return _read_exact(buf, 8)
    if tag_type == TAG_BYTE_ARRAY:
        (length,) = struct.unpack(">i", _read_exact(buf, 4))
        return _read_exact(buf, length)
    if tag_type == TAG_STRING:
        return _read_string(buf)
    if tag_type == TAG_LIST:
        (elem_type, length) = struct.unpack(">Bi", _read_exact(buf, 5))
        if length <= 0:
            return (elem_type, [])
        return (elem_type, [_read_payload(buf, elem_type) for _ in range(length)])
    if tag_type == TAG_COMPOUND:
        entries: List[Tuple[str, NbtTag]] = []
        while True:
            (child_type,) = struct.unpack(">B", _read_exact(buf, 1))
            if child_type == TAG_END:
                break
            child_name = _read_string(buf)
            child_val = _read_payload(buf, child_type)
            entries.append((child_name, NbtTag(child_type, child_val)))
        return entries
    if tag_type == TAG_INT_ARRAY:
        (length,) = struct.unpack(">i", _read_exact(buf, 4))
        return _read_exact(buf, length * 4)
    if tag_type == TAG_LONG_ARRAY:
        (length,) = struct.unpack(">i", _read_exact(buf, 4))
        return _read_exact(buf, length * 8)
    raise ValueError(f"Unknown NBT tag type: {tag_type}")


def _write_payload(out: io.BytesIO, tag_type: int, value: Any) -> None:
    if tag_type in (TAG_BYTE, TAG_SHORT, TAG_FLOAT, TAG_DOUBLE):
        out.write(value)
    elif tag_type == TAG_INT:
        out.write(struct.pack(">i", value))
    elif tag_type == TAG_LONG:
        out.write(struct.pack(">q", value))
    elif tag_type == TAG_BYTE_ARRAY:
        out.write(struct.pack(">i", len(value)))
        out.write(value)
    elif tag_type == TAG_STRING:
        _write_string(out, value)
    elif tag_type == TAG_LIST:
        elem_type, items = value
        out.write(struct.pack(">Bi", elem_type, len(items)))
        for item in items:
            _write_payload(out, elem_type, item)
    elif tag_type == TAG_COMPOUND:
        for child_name, child_tag in value:
            out.write(struct.pack(">B", child_tag.tag_type))
            _write_string(out, child_name)
            _write_payload(out, child_tag.tag_type, child_tag.value)
        out.write(b"\x00")
    elif tag_type == TAG_INT_ARRAY:
        out.write(struct.pack(">i", len(value) // 4))
        out.write(value)
    elif tag_type == TAG_LONG_ARRAY:
        out.write(struct.pack(">i", len(value) // 8))
        out.write(value)
    else:
        raise ValueError(f"Unknown NBT tag type: {tag_type}")


def parse_nbt(raw: bytes) -> Tuple[str, List[Tuple[str, NbtTag]]]:
    buf = io.BytesIO(raw)
    (root_type,) = struct.unpack(">B", _read_exact(buf, 1))
    if root_type != TAG_COMPOUND:
        raise ValueError(f"Expected root TAG_Compound (10), got {root_type}")
    root_name = _read_string(buf)
    root_val = _read_payload(buf, TAG_COMPOUND)
    trailing = buf.read()
    if trailing:
        raise ValueError(f"Unexpected {len(trailing)} trailing bytes after NBT root")
    return root_name, root_val


def serialize_nbt(root_name: str, root_val: List[Tuple[str, NbtTag]]) -> bytes:
    out = io.BytesIO()
    out.write(struct.pack(">B", TAG_COMPOUND))
    _write_string(out, root_name)
    _write_payload(out, TAG_COMPOUND, root_val)
    return out.getvalue()


def compound_get(entries: List[Tuple[str, NbtTag]], key: str) -> NbtTag | None:
    for k, v in entries:
        if k == key:
            return v
    return None


def compound_set_string(entries: List[Tuple[str, NbtTag]], key: str, new_val: str) -> None:
    for idx, (k, tag) in enumerate(entries):
        if k == key:
            entries[idx] = (k, NbtTag(TAG_STRING, new_val))
            return
    entries.append((key, NbtTag(TAG_STRING, new_val)))


def find_lootr_strings(tag_type: int, value: Any, path: str = "") -> List[str]:
    hits: List[str] = []
    if tag_type == TAG_STRING:
        if "lootr" in value.lower():
            hits.append(f"{path}={value}")
    elif tag_type == TAG_LIST:
        elem_type, items = value
        for i, item in enumerate(items):
            hits.extend(find_lootr_strings(elem_type, item, f"{path}[{i}]"))
    elif tag_type == TAG_COMPOUND:
        for k, child in value:
            if "lootr" in k.lower():
                hits.append(f"{path}.{k} (key)")
            hits.extend(find_lootr_strings(child.tag_type, child.value, f"{path}.{k}"))
    return hits


def rewrite_palette(palette_items: List[Any]) -> set[int]:
    rewritten_indices: set[int] = set()
    for idx, entry in enumerate(palette_items):
        name_tag = compound_get(entry, "Name")
        if name_tag is not None and name_tag.tag_type == TAG_STRING:
            if name_tag.value == "lootr:lootr_chest":
                compound_set_string(entry, "Name", TARGET_BLOCK)
                rewritten_indices.add(idx)
            elif name_tag.value.startswith("lootr:"):
                raise ValueError(f"Unexpected non-chest lootr palette block: {name_tag.value}")
    return rewritten_indices


def process_nbt_file(path: Path, apply_changes: bool) -> dict[str, Any]:
    raw_disk = path.read_bytes()
    is_gzip = raw_disk[:2] == b"\x1f\x8b"
    raw_nbt = gzip.decompress(raw_disk) if is_gzip else raw_disk

    root_name, root_val = parse_nbt(raw_nbt)

    # Verify lossless round-trip on untouched parse first
    if serialize_nbt(root_name, root_val) != raw_nbt:
        raise RuntimeError(f"Lossless round-trip check failed before edit on {path}")

    pre_hits = find_lootr_strings(TAG_COMPOUND, root_val)

    rewritten_palette_indices: set[int] = set()
    palette_tag = compound_get(root_val, "palette")
    if palette_tag is not None and palette_tag.tag_type == TAG_LIST:
        elem_type, items = palette_tag.value
        if elem_type == TAG_COMPOUND:
            rewritten_palette_indices |= rewrite_palette(items)

    palettes_tag = compound_get(root_val, "palettes")
    if palettes_tag is not None and palettes_tag.tag_type == TAG_LIST:
        elem_type, palette_lists = palettes_tag.value
        if elem_type == TAG_LIST:
            for sub_elem_type, sub_items in palette_lists:
                if sub_elem_type == TAG_COMPOUND:
                    rewritten_palette_indices |= rewrite_palette(sub_items)

    placements: List[dict[str, Any]] = []
    blocks_tag = compound_get(root_val, "blocks")
    if blocks_tag is not None and blocks_tag.tag_type == TAG_LIST:
        b_elem_type, blocks = blocks_tag.value
        if b_elem_type == TAG_COMPOUND:
            for b_idx, blk in enumerate(blocks):
                state_tag = compound_get(blk, "state")
                nbt_tag = compound_get(blk, "nbt")
                state_idx = state_tag.value if (state_tag and state_tag.tag_type == TAG_INT) else -1
                old_be_id = None
                if nbt_tag is not None and nbt_tag.tag_type == TAG_COMPOUND:
                    id_tag = compound_get(nbt_tag.value, "id")
                    if id_tag is not None and id_tag.tag_type == TAG_STRING:
                        old_be_id = id_tag.value

                is_rewritten_block = state_idx in rewritten_palette_indices
                is_lootr_be = old_be_id is not None and old_be_id.startswith("lootr:")

                if is_rewritten_block or is_lootr_be:
                    if nbt_tag is None or nbt_tag.tag_type != TAG_COMPOUND:
                        raise ValueError(f"Rewritten chest block #{b_idx} in {path} has no nbt compound")
                    compound_set_string(nbt_tag.value, "id", TARGET_BE_ID)
                    lt_tag = compound_get(nbt_tag.value, "LootTable")
                    loot_table = lt_tag.value if (lt_tag and lt_tag.tag_type == TAG_STRING) else None
                    placements.append({
                        "block_index": b_idx,
                        "state_index": state_idx,
                        "old_be_id": old_be_id,
                        "new_be_id": TARGET_BE_ID,
                        "loot_table": loot_table,
                    })

    post_hits = find_lootr_strings(TAG_COMPOUND, root_val)
    if post_hits:
        raise RuntimeError(f"Remaining lootr references after rewrite in {path}: {post_hits}")

    modified = bool(rewritten_palette_indices or placements)
    sha256_before = hashlib.sha256(raw_disk).hexdigest()
    sha256_after = sha256_before

    if modified:
        new_nbt = serialize_nbt(root_name, root_val)
        # Verify re-parse of serialized NBT
        rt_name, rt_val = parse_nbt(new_nbt)
        if serialize_nbt(rt_name, rt_val) != new_nbt:
            raise RuntimeError(f"Post-rewrite round-trip verification failed for {path}")
        if find_lootr_strings(TAG_COMPOUND, rt_val):
            raise RuntimeError(f"Post-rewrite re-parse still has lootr hits in {path}")

        new_disk = gzip.compress(new_nbt, compresslevel=6, mtime=0) if is_gzip else new_nbt
        sha256_after = hashlib.sha256(new_disk).hexdigest()

        if apply_changes:
            tmp_path = path.with_suffix(path.suffix + ".tmp")
            tmp_path.write_bytes(new_disk)
            os.replace(tmp_path, path)

    return {
        "modified": modified,
        "pre_lootr_hits": len(pre_hits),
        "post_lootr_hits": len(post_hits),
        "rewritten_palette_count": len(rewritten_palette_indices),
        "placements": placements,
        "sha256_before": sha256_before,
        "sha256_after": sha256_after,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Rewrite/verify KubeJS structure .nbt templates for 4U-LOOT-001")
    parser.add_argument("--root", required=True, help="Path to kubejs/data directory")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Simulate rewrite without modifying files")
    mode.add_argument("--apply", action="store_true", help="Apply rewrite atomically to .nbt files")
    mode.add_argument("--verify", action="store_true", help="Read-only scan asserting 0 lootr:* hits")
    parser.add_argument("--manifest", help="Optional path to write JSON audit manifest")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: root directory not found: {root}", file=sys.stderr)
        return 2

    nbt_files = sorted(root.rglob("*.nbt"))
    total_files = len(nbt_files)
    rewritten_files: List[dict[str, Any]] = []
    loot_table_counts: Counter[str] = Counter()
    old_be_id_counts: Counter[str] = Counter()
    total_placements = 0
    verify_hits: List[str] = []

    for f in nbt_files:
        rel = f.relative_to(root).as_posix()
        if args.verify:
            raw_disk = f.read_bytes()
            raw_nbt = gzip.decompress(raw_disk) if raw_disk[:2] == b"\x1f\x8b" else raw_disk
            root_name, root_val = parse_nbt(raw_nbt)
            hits = find_lootr_strings(TAG_COMPOUND, root_val)
            if hits:
                verify_hits.append(f"{rel}: {hits}")
        else:
            res = process_nbt_file(f, apply_changes=args.apply)
            if res["modified"]:
                total_placements += len(res["placements"])
                for p in res["placements"]:
                    loot_table_counts[str(p["loot_table"])] += 1
                    old_be_id_counts[str(p["old_be_id"])] += 1
                rewritten_files.append({
                    "file": rel,
                    "rewritten_palette_count": res["rewritten_palette_count"],
                    "placement_count": len(res["placements"]),
                    "placements": res["placements"],
                    "sha256_before": res["sha256_before"],
                    "sha256_after": res["sha256_after"],
                })

    if args.verify:
        summary = {
            "mode": "verify",
            "root": str(root),
            "total_nbt_files_scanned": total_files,
            "files_with_lootr_hits": len(verify_hits),
            "hits": verify_hits,
        }
        print(json.dumps(summary, indent=2))
        if args.manifest:
            Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
            Path(args.manifest).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        return 1 if verify_hits else 0

    summary = {
        "mode": "apply" if args.apply else "dry-run",
        "root": str(root),
        "target_block": TARGET_BLOCK,
        "target_be_id": TARGET_BE_ID,
        "total_nbt_files_scanned": total_files,
        "rewritten_file_count": len(rewritten_files),
        "total_placements_rewritten": total_placements,
        "old_be_id_counts": dict(old_be_id_counts.most_common()),
        "loot_table_counts": dict(loot_table_counts.most_common()),
        "rewritten_files": rewritten_files,
    }
    print(
        f"mode={summary['mode']} scanned={total_files} rewritten_files={len(rewritten_files)} "
        f"placements={total_placements} old_be_ids={dict(old_be_id_counts)}"
    )
    if args.manifest:
        Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
        Path(args.manifest).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
