# Touch2Aim

## ⚠️ Please read this first

> **Touch2Aim is an unofficial mod.** Valve, the game developers and the publishers have not given us explicit permission to use it. We do not know how they will treat its use. You could lose access to a game or have your account suspended. A successful test does not guarantee that the mod follows their rules or will be safe to use in the future.
>
> On Steam, the original game and the touch version share the same save files. **Back up your saves before setup.** Files could be damaged or synced to the cloud by mistake. **If you cannot accept these risks, do not install the mod.**

I wanted to play the rail shooters I already owned on a touchscreen. So I asked AI to help me make it happen.

This is Touch2Aim. Here you'll find the code we used and a record of the games I actually played. Your launcher and touchscreen may be different. Ask your AI to help you make it work on your PC.

This is a personal project. I can't offer support.

### Games and test results

<table>
  <tr>
    <th>Game</th>
    <th>Store</th>
    <th>Game version tested</th>
    <th>Linux (Proton)</th>
    <th>Windows</th>
    <th>Controls</th>
    <th>Notes</th>
  </tr>
  <!-- THE HOUSE OF THE DEAD: Remake -->
  <tr>
    <td rowspan="2">THE HOUSE OF THE DEAD: Remake</td>
    <td>GOG</td>
    <td>1.1.3</td>
    <td align="center">Yes</td>
    <td align="center">Yes</td>
    <td rowspan="2">Tap — Shoot<br>Lift — Reload<br>Hold — Skip</td>
    <td rowspan="2">Some controls may need a mouse or keyboard.</td>
  </tr>
  <tr>
    <td>Steam</td>
    <td>Build 24314285</td>
    <td align="center">Yes</td>
    <td align="center">Yes</td>
  </tr>
  <!-- THE HOUSE OF THE DEAD 2: Remake -->
  <tr>
    <td rowspan="2">THE HOUSE OF THE DEAD 2: Remake</td>
    <td>GOG</td>
    <td>20260203</td>
    <td align="center">Yes</td>
    <td align="center">Yes<sup>1</sup></td>
    <td>Tap — Shoot<br>Lift — Reload<br>Hold — Skip</td>
    <td>Some controls may need a mouse or keyboard.</td>
  </tr>
  <tr>
    <td>Steam</td>
    <td>—</td>
    <td align="center">—</td>
    <td align="center">—</td>
    <td>—</td>
    <td>Unsupported and untested</td>
  </tr>
  <tr>
    <td rowspan="2">Operation Wolf Returns: First Mission</td>
    <td>GOG</td>
    <td>0.30</td>
    <td align="center">Yes</td>
    <td align="center">Yes</td>
    <td>Tap — Shoot<br>Hold two fingers, then lift both — Throw a grenade</td>
    <td></td>
  </tr>
  <tr>
    <td>Steam</td>
    <td>—</td>
    <td align="center">—</td>
    <td align="center">—</td>
    <td>—</td>
    <td>Unsupported and untested</td>
  </tr>
</table>

<sup>1</sup> On Windows, we recommend **FULL SCREEN WINDOW** (borderless). Touch may stop working after Alt+Tab in exclusive fullscreen.

- **Yes** means I played the main game by touch on my PC. I can't promise that every screen works by touch.
- **—** means I haven't tested or added support for this version.

You may need to make changes after a game update or when you use a different version of Touch2Aim or a different touchscreen. I haven't tested the latest code on every setup.

## Aim with your finger

<a href="docs/images/introduction_2x2.png"><img src="docs/images/introduction_2x2.png" alt="A four-panel comic about aiming with your finger"></a>

Having trouble aiming with a mouse? Just tap the enemy.

**Tap to aim and shoot.**<br>
Other touch controls depend on the game.

## Let your AI handle the setup

<a href="docs/images/install_2x2.png"><img src="docs/images/install_2x2.png" alt="A four-panel comic about asking AI to set up Touch2Aim"></a>

1. Install a game you own. If you already play it on this PC, you're ready.
2. Give an AI that can work on your PC the link to this repository or its ZIP file. Send it the request below in any language you like.
3. If it asks, tell it **which game you want to play, where you bought it and how you usually start it**. “No launcher” and “I don't know” are fine answers.

Let the AI find the game files and check your PC settings. If you get a black screen when you start the game normally, mention that too.

This project does not include any games, third-party libraries, compiled programs or DLLs. If you have concerns, ask your AI to review the code before installing anything.

### A request you can copy

```text
If this is a ZIP file, unpack it first. Read START-HERE.md.
Use the game table in README.md and the test notes in docs to set up Touch2Aim on this PC.
If something doesn't work, find out why and adapt the code to my setup.
```

[Start here for AI](START-HERE.md) · [GOG on Linux](docs/gog-linux.md) · [GOG on Windows](docs/gog-windows.md) · [Steam on Linux](docs/steam-linux.md) · [Steam on Windows](docs/steam-windows.md)

## Who did what?

AI created most of the code, text and comics. I used mainly GPT-6.3 Astra for the code, and ChatGPT and Claude for the comics. My job? Play the games and see what actually worked.

## License and rights

The [MIT License](LICENSE) covers the source code and documentation. It does not cover the images in `docs/images/`, the games, third-party software or trademarks.

### Characters and comics

The characters in these comics are my own original work. I made them and the comics with the help of AI.

You may:

- share the comics unchanged when you share or write about Touch2Aim
- make fan art of the characters and share it for free

Please do not:

- sell the comics or pictures of the characters, or use them in ads or products
- say that you created the characters or the comics
- suggest that I made or support your work
- use the characters in sexual or hateful content

### Games and trademarks

THE HOUSE OF THE DEAD is a game series and trademark of SEGA. Operation Wolf is a game series from TAITO. This project has no ties to SEGA, MegaPixel Studio, Forever Entertainment, TAITO, Microids, Virtuallyz Gaming, Valve or GOG. All other names belong to their owners.
