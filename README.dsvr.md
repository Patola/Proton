# Proton for the Dead Space (2008) VR mod (DSVR)

This branch is Proton Experimental `bleeding-edge`
(`experimental-bleeding-edge-11.0-487819-20261205`, Valve commit `373b001c`)
plus one Wine commit that makes `VK_KHR_win32_keyed_mutex` work on Linux.

The [DSVR mod](https://talemann-vr.com/DeadSpace/instructions.html) copies each
D3D9/DXVK frame into shared D3D11 textures protected by keyed mutexes, which
its OpenXR side then reads. With stock Proton those copies never happen
(black screen or garbage in the headset): see the Wine commit
`win32u: Fix VK_KHR_win32_keyed_mutex for vkQueueSubmit.` in the `wine`
submodule (`Patola/wine`, branch `dsvr-bleeding-edge`) for details.

## Using it with Dead Space (Steam app 17470)

1. Install the mod, then make sure `Dead Space.exe` is unpacked
   (no SteamStub) and Large Address Aware. The mod's Windows installer does
   this with PowerShell + Steamless, which doesn't run under Proton; run
   `dsvr/patcher/steamless/Steamless.CLI.exe` with Mono on Linux and set the
   LAA flag (0x20 in the PE characteristics) yourself.
2. Extract the release tarball into `~/.local/share/Steam/compatibilitytools.d/`,
   restart Steam and select **proton-dsvr** for the game.
3. Start SteamVR first, then use these launch options:

   ```
   PROTON_USE_WOW64=1 WINEDLLOVERRIDES="dinput8=n,b;openxr_loader=n,b;d3d9_dxvk=n,b;dsvr_tex=n,b;dsvr_core=n,b" %command%
   ```

   `PROTON_USE_WOW64=1` is required: the game is 32-bit and SteamVR's Linux
   OpenXR runtime is 64-bit only.

## Building

```
git clone --recurse-submodules -b dsvr-bleeding-edge https://github.com/Patola/Proton.git
mkdir build && cd build
../Proton/configure.sh --enable-ccache --build-name=proton-dsvr
make install   # or: make redist
```
