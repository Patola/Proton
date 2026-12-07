# Dead Space VR mod (DSVR) on Linux with Proton Renegade

This guide gets the
[Dead Space (2008) VR mod](https://talemann-vr.com/DeadSpace/instructions.html)
working on Linux with [Proton Renegade](../../README.md). With Valve's Proton,
the game starts but the headset only shows a black or flickering image.
Proton Renegade has the Wine fix that the mod needs.

**Installing the mod is not enough.** On Linux you need all four of these:

1. **Proton Renegade**, selected for Dead Space (steps 1 and 2);
2. **the VR mod**, installed with its Windows installer through Protontricks
   (steps 3 and 4);
3. **`Dead Space.exe` prepared for the mod** with `dsvr-patch-exe.sh`
   (step 5). The mod's installer does this on Windows, but it can't under
   Linux, and without it the game crashes or the mod doesn't load;
4. **the launch options** from step 6.

It has been tested with the **Steam version** of Dead Space, SteamVR and a
Steam Frame headset on an AMD graphics card. The mod also supports the **GOG
version**; see [Using the GOG version](#using-the-gog-version) below.

**Already using Proton DSVR?** Proton Renegade replaces it. Install Proton
Renegade (step 1) and choose it instead of `proton-dsvr` (step 2). The mod,
the prepared `Dead Space.exe` and the launch options stay as they are.

## What you need

- **Dead Space (2008)** from Steam (or GOG, see [Using the GOG version](#using-the-gog-version)).
- **SteamVR** working with your headset.
- **Protontricks**, to run the mod's Windows installer.
  - Arch / Manjaro: `protontricks` (AUR), or the Flatpak version
  - Other distributions: see [protontricks installation](https://github.com/Matoking/protontricks#installation)
- **Mono**, a small runtime used once to prepare the game file (step 5).
  Only needed for the Steam version.
- From the latest [Proton Renegade release](https://github.com/Patola/Proton/releases),
  download **both** of these files:
  - `proton-renegade-<version>.tar.xz`: Proton Renegade itself
    (for example `proton-renegade-11.0-20261207.tar.xz`)
  - `dsvr-patch-exe.sh`: a small script that prepares `Dead Space.exe` for the mod
- The **VR mod installer** (`DSVR_1.4.2_Setup.exe` at the time of writing), see step 3.

In the commands below, replace `proton-renegade-11.0-20261207` with the
version you downloaded.

## Step 1: Install Proton Renegade

Extract the `.tar.xz` file into Steam's `compatibilitytools.d` folder. In a
terminal:

```
mkdir -p ~/.steam/root/compatibilitytools.d
tar -xf ~/Downloads/proton-renegade-11.0-20261207.tar.xz -C ~/.steam/root/compatibilitytools.d
```

If you use the Flatpak version of Steam, use
`~/.var/app/com.valvesoftware.Steam/data/Steam/compatibilitytools.d` instead.

Then **restart Steam** completely (Steam menu → Exit, then start it again).

## Step 2: Make Dead Space use Proton Renegade

1. In your Steam library, right-click **Dead Space** → **Properties** → **Compatibility**.
2. Tick **Force the use of a specific Steam Play compatibility tool**.
3. Choose **proton-renegade-11.0-20261207** (or the version you installed) from the list.
4. Start the game once without the mod, wait for the main menu, then quit.
   This lets Proton set up the game's Windows environment, which the next
   step needs.

## Step 3: Download the VR mod

On the [DSVR page](https://talemann-vr.com/DeadSpace/instructions.html), click
**Download the installer**. You get a file named like `DSVR_1.4.2_Setup.exe`
(the version number changes with new releases). Save it, for example in your
`Downloads` folder.

## Step 4: Install the VR mod with Protontricks

The installer is a Windows program. Protontricks runs it inside the same
Windows environment Proton uses for Dead Space (Steam app ID `17470`). In a
terminal (if your file has a newer version number, change the name to match):

```
protontricks-launch --appid 17470 ~/Downloads/DSVR_1.4.2_Setup.exe
```

With the Flatpak version of Protontricks:

```
flatpak run --command=protontricks-launch com.github.Matoking.protontricks --appid 17470 ~/Downloads/DSVR_1.4.2_Setup.exe
```

Go through the installer as on Windows. It should find the game folder by
itself. If it asks for it, your Linux files are on drive `Z:`, for example
`Z:\home\yourname\.local\share\Steam\steamapps\common\Dead Space`.

Near the end, the installer tries to modify `Dead Space.exe` so the game can
use more memory. **On Linux this part doesn't work**, even though the installer
will usually finish as if everything went fine (or it may show an error).
That's expected: step 5 takes care of it. **Don't skip step 5.**

## Step 5: Prepare Dead Space.exe

The Steam version of `Dead Space.exe` has a copy-protection layer from
Steam that stops the mod from hooking into the game. The game (Steam and GOG
versions) can also only use 2 GB of memory, which isn't enough for VR
resolutions. The mod includes a
tool that fixes both, but its Windows installer can't run it under Linux.
`dsvr-patch-exe.sh` does it for you.

1. Install Mono (only needed for this step, and only for the Steam version):
   - Arch / Manjaro / SteamOS: `sudo pacman -S mono`
   - Fedora: `sudo dnf install mono-core`
   - Debian / Ubuntu / Mint: `sudo apt install mono-complete`
2. Run the script:

   ```
   bash ~/Downloads/dsvr-patch-exe.sh
   ```

   It finds the Steam version of the game by itself. For the GOG version, or
   if it can't find the game, give it the game folder (the one that contains
   `Dead Space.exe`):
   `bash ~/Downloads/dsvr-patch-exe.sh "/path/to/Dead Space"`

Your original file is kept as `Dead Space.exe.dsvr_orig`. To put it back, run
`bash ~/Downloads/dsvr-patch-exe.sh --undo`.

**Run the script again** whenever the game gets updated or its files are
restored (for example with Steam's "Verify integrity of game files"), because
that brings back the original file.

## Step 6: Set the launch options

Right-click **Dead Space** → **Properties** → **General**, and paste this into
**Launch Options**:

```
PROTON_USE_WOW64=1 WINEDLLOVERRIDES="dinput8=n,b;openxr_loader=n,b;d3d9_dxvk=n,b;dsvr_tex=n,b;dsvr_core=n,b" %command%
```

- `PROTON_USE_WOW64=1` lets the game, which is an old 32-bit program, talk to
  SteamVR, which only exists in 64-bit on Linux. Without it you get no VR.
- `WINEDLLOVERRIDES=...` tells Proton to load the mod's files instead of its
  own versions of them.

## Step 7: Play

1. Start **SteamVR** and make sure your headset and controllers are connected.
2. Start **Dead Space** from Steam.
3. In the game, hold **Y** to open the mod's menu.

## Using the GOG version

The mod works with the GOG version too. On Linux it is usually played through
a launcher such as [Heroic](https://heroicgameslauncher.com/) or
[Lutris](https://lutris.net/). We have only tested the Steam version, so the
names of the settings below may differ slightly in your launcher. The idea is
the same:

1. Install Proton Renegade as in step 1. Heroic and Lutris also list the
   Proton versions in Steam's `compatibilitytools.d` folder; restart the
   launcher after installing.
2. In the game's settings in your launcher, choose **Proton Renegade** as the
   Wine/Proton version, then start the game once and quit.
3. Download the mod installer (step 3) and run it inside the game's Wine
   prefix, using your launcher's option to run an `.exe` in the game's prefix
   (in Heroic: game settings → **Run EXE on Prefix**). Protontricks isn't
   needed. If the installer asks for the game folder, see step 4.
4. Run `dsvr-patch-exe.sh` with the game folder, as in step 5. The GOG version
   has no Steam copy protection, so Mono isn't needed.
5. Instead of Steam's launch options, add these two **environment variables**
   in the game's settings in your launcher:
   - `PROTON_USE_WOW64` = `1`
   - `WINEDLLOVERRIDES` = `dinput8=n,b;openxr_loader=n,b;d3d9_dxvk=n,b;dsvr_tex=n,b;dsvr_core=n,b`
6. Start SteamVR, then the game.

## If something goes wrong

- **The game crashes right after starting:** step 5 wasn't done, or Steam
  restored the original `Dead Space.exe`. Run `dsvr-patch-exe.sh` again.
- **The game runs on the monitor but nothing appears in the headset:**
  SteamVR wasn't running when you started the game, `PROTON_USE_WOW64=1` is
  missing from the launch options, or the game isn't set to use **Proton
  Renegade**.
- **The headset shows black, green or smeared images:** the game isn't using
  **Proton Renegade** (check step 2).
- The mod writes a log to `Dead Space/dsvr/dsvr.log`. To also get a Proton
  log, add `PROTON_LOG=1` at the start of the launch options; the log is saved
  as `steam-17470.log` in your home folder.

Please report problems with Proton Renegade at
<https://github.com/Patola/Proton/issues>, not on Valve's issue tracker.

## Technical details

The mod copies each frame from the game's D3D9 renderer into shared D3D11
textures protected by keyed mutexes. Wine's Vulkan side handled those wrongly:
the mutex lookups always failed, and once fixed, the GPU received garbage
semaphore values. Proton Renegade carries the Wine commit
`win32u: Fix VK_KHR_win32_keyed_mutex for vkQueueSubmit.`, which fixes this,
in its `wine` submodule ([Patola/wine](https://github.com/Patola/wine), branch
`proton-renegade`). The commit message has the details.

The fix was first released as Proton DSVR, from the
[`dsvr-bleeding-edge`](https://github.com/Patola/Proton/tree/dsvr-bleeding-edge)
branch. How Proton Renegade is built is described in
[renegade/README.md](../README.md).
