# Discord status (`config/craftpresence.json`)

What players' Discord shows, from the CraftPresence mod. Client only.

## THE DISCORD APPLICATION ID (one line to swap)

`generalSettings` -> `"clientId": "1182610212121743470"`

That is TerraFirmaGreg's Discord application ("TerraFirmaGreg 1.20.1"). The title is set here by
`displaySettings.presenceData.appName`. If Discord ignores that and still shows the old title, the only way
is an application of our own named "Dingaloo's Civilization": put its ID in `clientId`. Image keys belong to
the application, so it then needs an image uploaded as `tfg-icon` (the key this file uses everywhere).

## Changed against the TerraFirmaGreg file

| Setting | Now |
|---|---|
| `appName` | `Dingaloo's Civilization` |
| `largeImageText` | `Dingaloo's Civilization` |
| `gameState`, `smallImageText` | server message only (pack name removed) |
| `serverData`, `realmData` | `Playing Multiplayer` (was the server's MOTD) |

The file ends without a newline on purpose: CraftPresence writes it that way.
