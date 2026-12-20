Proton Renegade
===============

**Proton Renegade** is an unofficial build of Valve's [Proton][valve-proton]
that carries fixes Valve's Proton does not:

- fixes Valve refused, so far because they were written with the help of an
  LLM, which Valve's [LLM policy][llm-policy] does not accept;
- fixes for bug reports Valve has not answered;
- fixes that non-Steam games and VR mods need.

It is Valve's newest Proton, **Proton Experimental bleeding-edge**, plus those
fixes, and it is rebuilt on top of each new bleeding-edge. Each game or mod
has its own branch here. The fixes are brought together, tested and released
on the `proton-renegade` branch, and every [release][releases] lists each game
it fixes, Valve's bug report for it, and why the fix is here and not in
Valve's Proton. A fix is dropped once Valve's Proton fixes the game itself.

> Proton Renegade is not made or supported by Valve. Please report problems
> with it [here][issues], not on Valve's issue tracker.

It is also an option on [Yakuda Connect](https://github.com/yakuda-stack/yakuda-connect/), a friendly GUI for WiVRn.

[valve-proton]: https://github.com/ValveSoftware/Proton
[llm-policy]: https://github.com/ValveSoftware/Proton#llm-policy
[releases]: https://github.com/Patola/Proton/releases
[issues]: https://github.com/Patola/Proton/issues


Games and mods fixed
--------------------

This list is generated from [renegade/fixes.json](renegade/fixes.json) each
time a build is made.

<!-- renegade-fixes:begin -->
| Game or mod | Type | Valve's report | Why it is here |
|---|---|---|---|
| [Little Nightmares VR: Altered Echoes](#little-nightmares-vr-altered-echoes) | Steam game, VR | [#9836](https://github.com/ValveSoftware/Proton/issues/9836) | Refused upstream (LLM policy) |
| [Dead Space (2008) with the Dead Space VR mod (DSVR)](#dead-space-2008-with-the-dead-space-vr-mod-dsvr) · [setup guide](renegade/games/DeadSpaceVR.md) | VR mod, Steam or GOG game | [#293](https://github.com/ValveSoftware/Proton/issues/293) | Not sent upstream: Valve's LLM policy covers its Wine |
| [Aces of Thunder](#aces-of-thunder) | Steam game, VR | [#9464](https://github.com/ValveSoftware/Proton/issues/9464) | Proposed on Valve's report, not picked up yet |
| [Scanner Sombre](#scanner-sombre) | Steam game, VR | [#10296](https://github.com/ValveSoftware/Proton/issues/10296) | No answer on Valve's report |
| [DOOM VFR](#doom-vfr) | Steam game, VR | [#5245](https://github.com/ValveSoftware/Proton/issues/5245) | No fix from Valve; the workaround patches the game |
| [I'm Surrounded by Classical Beauties!](#im-surrounded-by-classical-beauties) | Steam game, flatscreen and VR | [#10481](https://github.com/ValveSoftware/Proton/issues/10481) | No Wine or Proton implementation of these Windows APIs |
| [5089: The Action RPG](#5089-the-action-rpg) | Steam game, VR | [#10503](https://github.com/ValveSoftware/Proton/issues/10503) | Not sent upstream (LLM policy) |
| [Far Cry with the Far Cry VR mod](#far-cry-with-the-far-cry-vr-mod) | VR mod, Steam game | [#715](https://github.com/ValveSoftware/Proton/issues/715) | Not sent upstream (LLM policy) |

### Little Nightmares VR: Altered Echoes

[Steam 2482940](https://store.steampowered.com/app/2482940/)

- **Problem with Valve's Proton:** Crashes at startup. It only ran with `PROTON_LOG=+openxr` in the launch options.
- **Cause:** The game's Unity OpenXR plugin creates its Vulkan device twice. On the second call it passes queue settings that live in stack memory that has already been reused, so Proton reads garbage (in the crashing case, a request for about 4 billion queues). The extra logging of `+openxr` happened to leave usable bytes in that memory.
- **Fix:** wineopenxr checks the game's queue requests against what the GPU offers before creating the device. Valid requests pass through untouched, so other OpenXR games are not affected; invalid ones are dropped or clamped, and a `fixme:openxr:sanitize_queue_create_infos` line is logged when that happens. In `wineopenxr`: branch [`lnvr-wineopenxr-queues`](https://github.com/Patola/Proton/tree/lnvr-wineopenxr-queues).
- **Valve's report:** [ValveSoftware/Proton#9836](https://github.com/ValveSoftware/Proton/issues/9836).
- **Why it is here:** Sent to Valve as [ValveSoftware/Proton#10463](https://github.com/ValveSoftware/Proton/pull/10463) on 2026-12-07. Valve closed it the same day, pointing to its LLM policy.
- **Credit:** Cláudio 'Patola' Sampaio, with Claude (Anthropic).
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: starts and plays. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in [proton-renegade-11.0-20261210](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261210): Starts and plays. Steam Frame through SteamVR; tested by Patola on 2026-12-11.
  - in [proton-renegade-11.0-20261207](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261207): works; tested by Patola on 2026-12-07.
  - in [proton-11.0-3-lnvr1](https://github.com/Patola/Proton/releases/tag/proton-11.0-3-lnvr1): AMD Radeon RX 7900 XTX (RADV, Mesa 26.3.1); Steam Frame and Meta Quest 3 through SteamVR 2.19.6 beta and WiVRn.

### Dead Space (2008) with the Dead Space VR mod (DSVR)

[Steam 17470](https://store.steampowered.com/app/17470/) · [the mod](https://talemann-vr.com/DeadSpace/instructions.html) · **[setup guide](renegade/games/DeadSpaceVR.md)**

- **Problem with Valve's Proton:** With the VR mod installed, the game runs but the headset shows only a black or flickering image.
- **Cause:** The mod copies each frame from the game's D3D9 renderer into shared D3D11 textures guarded by keyed mutexes. Wine handled `VK_KHR_win32_keyed_mutex` with `vkQueueSubmit` wrongly: every mutex lookup failed, and once that was fixed the GPU received garbage semaphore values.
- **Fix:** One Wine commit, `win32u: Fix VK_KHR_win32_keyed_mutex for vkQueueSubmit.`, fixes three bugs in win32u and winevulkan. In `wine`: branch [`dsvr-bleeding-edge`](https://github.com/Patola/wine/tree/dsvr-bleeding-edge) in Patola/wine, used by the Proton branch [`dsvr-bleeding-edge`](https://github.com/Patola/Proton/tree/dsvr-bleeding-edge).
- **Valve's report:** [ValveSoftware/Proton#293](https://github.com/ValveSoftware/Proton/issues/293). Valve's report for the game itself. The VR mod's problem was [reported there](https://github.com/ValveSoftware/Proton/issues/293#issuecomment-7498173624) on 2026-12-07.
- **Why it is here:** The fix is in Wine. Valve's LLM policy rules out LLM-written contributions to Proton and to its Wine submodule, and this fix was written with Claude, so it was not sent.
- **How to use it:** Installing the mod is not enough. Follow the [Dead Space VR setup guide](renegade/games/DeadSpaceVR.md): it installs the mod with Protontricks, prepares `Dead Space.exe` with `dsvr-patch-exe.sh` (attached to the release; on Linux the mod's installer cannot do this step), and sets these launch options: `PROTON_USE_WOW64=1 WINEDLLOVERRIDES="dinput8=n,b;openxr_loader=n,b;d3d9_dxvk=n,b;dsvr_tex=n,b;dsvr_core=n,b" %command%`.
- **Credit:** Cláudio 'Patola' Sampaio, with Claude (Anthropic). The DSVR mod itself is from [talemann-vr.com](https://talemann-vr.com/DeadSpace/instructions.html).
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: the game shows in the headset. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in [proton-renegade-11.0-20261210](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261210): The game shows in the headset. Steam Frame through SteamVR; tested by Patola on 2026-12-11.
  - in [proton-renegade-11.0-20261207](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261207): works; tested by Patola on 2026-12-07.
  - in [proton-dsvr-11.0-20261205](https://github.com/Patola/Proton/releases/tag/proton-dsvr-11.0-20261205): Steam version, intro and early gameplay; Steam Frame through SteamVR; AMD Radeon RX 7900 XTX.

### Aces of Thunder

[Steam 2754090](https://store.steampowered.com/app/2754090/)

- **Problem with Valve's Proton:** In VR the world is drawn wrong: an upside-down plane over a lake, with shapes floating around.
- **Cause:** The game's VR multiview renders both eyes to the same render target array index, which vkd3d-proton cannot express.
- **Fix:** vkd3d-proton tells the game it has no view instancing (the `ATTEMPTS_COMPLEX_MULTIVIEW` workaround it already uses for Space Engineers 2), so the game uses its own stereo path without multiview. It is matched by Steam app ID, because War Thunder uses the same `aces.exe`. In `vkd3d-proton`: branch [`aot-no-view-instancing`](https://github.com/Patola/vkd3d-proton/tree/aot-no-view-instancing) in Patola/vkd3d-proton, used by the Proton branch [`aot-no-view-instancing`](https://github.com/Patola/Proton/tree/aot-no-view-instancing).
- **Valve's report:** [ValveSoftware/Proton#9464](https://github.com/ValveSoftware/Proton/issues/9464).
- **Why it is here:** DawsSangio posted the fix on Valve's report on 2026-11-30 and asked Valve to include it. As of 2026-12-07 it is in neither Proton nor vkd3d-proton. DawsSangio found and wrote it with the help of Claude, and says so in the report. The game's startup crash, which Valve fixed in bleeding-edge, is fixed here too, since Renegade is built on bleeding-edge.
- **Credit:** [DawsSangio](https://github.com/DawsSangio) found the cause and wrote the workaround, with Claude (Anthropic). The commit is carried here with DawsSangio as its author.
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: the VR world is drawn correctly. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in [proton-renegade-11.0-20261210](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261210): The VR world is drawn correctly. Steam Frame through SteamVR; tested by Patola on 2026-12-11.
  - in [proton-renegade-11.0-20261207](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261207): works; tested by Patola on 2026-12-07.
  - in [aot-no-view-instancing-1](https://github.com/DawsSangio/vkd3d-proton/releases/tag/aot-no-view-instancing-1): DawsSangio: NVIDIA RTX 4070 Super, Meta Quest 3 through WiVRn. Patola: AMD Radeon RX 7900 XTX (flights, plane changes, menus, walking around).

### Scanner Sombre

[Steam 475190](https://store.steampowered.com/app/475190/)

- **Problem with Valve's Proton:** In VR, the game crashes when you start a new game, while the first level loads.
- **Cause:** The game restarts OpenVR on every level load (Unity 5.4) and keeps using OpenVR interfaces it got before the restart. Proton destroyed them all when OpenVR shut down and created new ones afterwards, often at the same addresses with different functions behind them. The game then crashed either calling `IVRSettings::GetBool` through the wrapper Mono had made for `IVROverlay::GetOverlayName`, or calling `IVRSystem` on a freed object.
- **Fix:** Proton's vrclient keeps every OpenVR interface for the life of the process, hands the same one out again, and points them all at the new session as soon as OpenVR starts again. That is how Windows behaves, where these interfaces are static in vrclient.dll. In `vrclient`: branch [`scanner-sombre-vrclient-fntables`](https://github.com/Patola/Proton/tree/scanner-sombre-vrclient-fntables).
- **Valve's report:** [ValveSoftware/Proton#10296](https://github.com/ValveSoftware/Proton/issues/10296).
- **Why it is here:** MaxandreOgeret reported it on 2026-10-22 with the cause and a proposed fix, but without a patch. As of 2026-12-08 Valve has not replied. This fix follows that analysis and was written with Claude.
- **Credit:** Cause found by [MaxandreOgeret](https://github.com/MaxandreOgeret) in Valve's report. Fix by Cláudio 'Patola' Sampaio, with Claude (Anthropic).
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: New Game loads the first level and plays after the game's OpenVR restart, no crash. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in [proton-renegade-11.0-20261210](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261210): New Game loads the first level and plays after the game's OpenVR restart, no crash. Not yet tested on WiVRn. Steam Frame through SteamVR; tested by Patola on 2026-12-11.
  - in `proton-renegade-11.0-20261207 plus a first version of this fix (test build)`: That version kept only the function tables: it passed on 2026-12-08, but on the 2026-12-10 base the game then crashed calling `IVRSystem` on a freed object.

### DOOM VFR

[Steam 650000](https://store.steampowered.com/app/650000/)

- **Problem with Valve's Proton:** Quits at startup with "FATAL ERROR: vkAcquireNextImageKHR failed with error (VK_SUBOPTIMAL_KHR)"; it last worked in Proton 5.13. On AMD GPUs (RADV) the picture can also show only the left eye, or be black in 3D.
- **Cause:** The game creates its swapchain at a fixed size while its window is still 32x32, so the first image request returns `VK_SUBOPTIMAL_KHR`, and the game treats anything but `VK_SUCCESS` there as fatal. Windows presents such a swapchain scaled and doesn't report it. Separately, RADV's DCC compression breaks the game's rendering; Mesa already turns DCC off for DOOM (2016), same engine, but not for DOOM VFR.
- **Fix:** Wine reports `VK_SUBOPTIMAL_KHR` only for window changes after a swapchain is created, as Windows does; a size the game chose at creation is presented scaled. This is a general change, not a DOOM VFR special case, and the first of its two commits also stops Wine from dropping the game's swapchain extensions (the bug traced in [ValveSoftware/Proton#1026](https://github.com/ValveSoftware/Proton/issues/1026)). Proton also sets `radv_disable_dcc=true` for this game. In `wine (win32u), proton`: branch [`doom-vfr-suboptimal`](https://github.com/Patola/Proton/tree/doom-vfr-suboptimal).
- **Valve's report:** [ValveSoftware/Proton#5245](https://github.com/ValveSoftware/Proton/issues/5245).
- **Why it is here:** Reported in 2021. On 2026-11-22 ploki found the cause by disassembling the game and posted a workaround that patches the game in memory at every launch, suggesting the Proton-side fix used here. As of 2026-12-08 Valve has not taken it up. Written with Claude.
- **How to use it:** No launch options are needed. The game has no stick turning: turn physically, with a SteamVR controller binding for your controller such as the Recommended one, and the game's smooth locomotion option if you like. The console binds posted on Steam's forums for Index controllers don't help on Steam Frame or Touch controllers.
- **Credit:** [ploki](https://github.com/ploki) found both causes in Valve's report; [jonah-andermin](https://github.com/jonah-andermin) traced the swapchain extension bug in Dark Souls: Remastered's report. Fixes by Cláudio 'Patola' Sampaio, with Claude (Anthropic).
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: starts with no launch options, and both eyes render. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in [proton-renegade-11.0-20261210](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261210): Starts and plays with no launch options; both eyes render. Steam Frame through SteamVR; tested by Patola on 2026-12-11.
  - in `proton-renegade-11.0-20261207 plus this fix (test build)`: Starts and plays with no launch options; both eyes render on an AMD Radeon RX 7900 XTX (Mesa confirms the DCC setting is applied); tested by Patola on 2026-12-08. Without the DCC setting the menu showed only the left eye.

### I'm Surrounded by Classical Beauties!

[Steam 2765200](https://store.steampowered.com/app/2765200/) · [video: played in VR through WiVRn](https://youtu.be/U_SYRBGyX94)

- **Problem with Valve's Proton:** Crashes at startup, in flatscreen and VR mode alike: a Unity crash report flashes and the game quits.
- **Cause:** Its video plugin, AVPro Video, plays the game's encrypted HLS videos through Windows' WinRT `MediaPlayer` and `AdaptiveMediaSource`, with the game supplying the keys at runtime. Wine's `MediaPlayer` is a stub and `AdaptiveMediaSource` does not exist, so AVPro crashes on its first call.
- **Fix:** Wine gets the WinRT playback classes AVPro uses: `MediaPlayer` with its playback session and frame server, `MediaPlaybackItem`, `MediaSource`, and an HLS `AdaptiveMediaSource` that asks the game for each resource, as Windows does. The renditions are decrypted (CENC `cbcs`), merged into one fragmented MP4 stream and played with Media Foundation's media engine, which copies the frames into the game's textures; the media engine also learns to restart a video that has ended when it is played again, as Windows does. DXVK gets `CreateDirect3D11SurfaceFromDXGISurface`, which AVPro uses to hand over those textures. In `wine, dxvk`: branch [`classical-beauties-winrt-media`](https://github.com/Patola/wine/tree/classical-beauties-winrt-media) in Patola/wine and [`classical-beauties-winrt-media`](https://github.com/Patola/dxvk/tree/classical-beauties-winrt-media) in Patola/dxvk, used by the Proton branch [`classical-beauties-winrt-media`](https://github.com/Patola/Proton/tree/classical-beauties-winrt-media).
- **Valve's report:** [ValveSoftware/Proton#10481](https://github.com/ValveSoftware/Proton/issues/10481).
- **Why it is here:** Neither Wine, wine-staging nor GE-Proton implement Windows' WinRT media playback beyond a stub, so the game fails on all of them. The fix was written with Claude, so it was not sent to Valve: Valve's LLM policy rules out LLM-written contributions to Proton and to its Wine submodule.
- **Other games:** The game plays its videos with AVPro Video's WinRT backend: encrypted HLS videos, with keys the game supplies at runtime, through Windows' `MediaPlayer` and `AdaptiveMediaSource`. Other interactive live-action (FMV) games that play their videos the same way will probably work with this build too, or need only small changes. Suggestions and reports for such games are welcome: please [open an issue](https://github.com/Patola/Proton/issues) with the game's name and, if you can, a log from the launch options `PROTON_LOG=1 %command%`.
- **Credit:** Cláudio 'Patola' Sampaio, with Claude (Anthropic).
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: starts and runs in VR. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in [proton-renegade-11.0-20261211](https://github.com/Patola/Proton/releases/tag/proton-renegade-11.0-20261211): VR through WiVRn 26.11 on the Steam Frame (SteamOS ARM64 beta 0.5.11), Mesa 26.3.1: works, as [this video](https://youtu.be/U_SYRBGyX94) shows. Tested by Patola on 2026-12-13.
  - in `proton-renegade-11.0-20261210 plus this work (test build)`: VR: shows in the headset with correct 3D, plays smoothly with the audio in sync; choices with the controllers; chapter select and the plot map load videos at once. Steam Frame through SteamVR 2.19.7; the Meta Quest 3 was not tested. Playing a chapter's last video again after it ended, fixed after the first VR test, was checked with a test program, not in the game. Tested by Patola on 2026-12-12.
  - in `proton-renegade-11.0-20261210 plus this work (test build)`: Flatscreen: the intro, the settings, a new game and 15 videos into chapter 2, through several choices; each choice menu keeps looping until a choice is made; quits normally. Tested by Patola on 2026-12-12.

### 5089: The Action RPG

[Steam 414510](https://store.steampowered.com/app/414510/) · [video: played in VR on the Steam Frame through SteamVR](https://youtu.be/6L9pf6EwUOg)

- **Problem with Valve's Proton:** Flatscreen works, but VR doesn't. The game stops at startup with a shader compile error (`PostShadowFilter.frag`: "#extension directive is not allowed in the middle of a shader"). With that worked around, the headset shows only a corner of each eye, and the rest is black: a thin band at the top at the usual render resolution.
- **Cause:** Two separate problems. The game's VR library (Phr00t's JMonkeyVR, on jMonkeyEngine) builds its shadow shader so that an `#extension` line lands after code; Mesa refuses that unless its `allow_glsl_extension_directive_midshader` option is on. And jMonkeyEngine leaves OpenGL's scissor test on, at the size of the last view it drew (the desktop window), while SteamVR's Linux client copies an OpenGL eye picture with `glBlitFramebuffer`, which the scissor test clips, and never turns it off. So only a window-sized corner of each eye reached the headset.
- **Fix:** Proton's vrclient turns the scissor test off while it hands an OpenGL eye picture to the VR runtime, and back on afterwards. This is a general change for every OpenGL game that uses OpenVR, not a special case for this game. Proton also turns Mesa's `allow_glsl_extension_directive_midshader` on for this game, and for 4089: Ghost Within (see below). In `vrclient, proton`: branch [`phr00t-5089-vr`](https://github.com/Patola/Proton/tree/phr00t-5089-vr).
- **Valve's report:** [ValveSoftware/Proton#10503](https://github.com/ValveSoftware/Proton/issues/10503).
- **Why it is here:** Patola reported the game on Valve's tracker on 2026-12-20, after this fix was released here. The fix was written with Claude, so it was not sent to Valve: Valve's LLM policy rules out LLM-written contributions to Proton.
- **How to use it:** No launch options are needed: start the game's VR entry. In Effects Config, leave SSAO/Toon mode off: with it on, some objects are shaded differently in each eye; that is the game's own effect, not Proton's. Under WiVRn with xrizer, the VR controllers may do nothing or very little, as in some other OpenVR games (Seeking Dawn, for one); that is a known xrizer issue this build doesn't fix. The keyboard works.
- **Other games:** 4089: Ghost Within ([Steam 329770](https://store.steampowered.com/app/329770/)), from the same developer and on the same engine, gets the same Mesa setting. Tested by Patola on 2026-12-20 on the Steam Frame through SteamVR: with Valve's Proton 11.0-3 it fails just as 5089 does, and with `proton-renegade-11.0-20261218 (test build)` it works. The VR controllers don't work in 4089: unlike 5089's, its Steam page doesn't list tracked-controller support. The OpenGL picture fix applies to any OpenGL game that uses OpenVR. Reports for these games are welcome: please [open an issue](https://github.com/Patola/Proton/issues) with a log from the launch options `PROTON_LOG=1 %command%`.
- **Credit:** Cláudio 'Patola' Sampaio, with Claude (Anthropic).
- **Tested:**
  - in `proton-renegade-11.0-20261218 (test build)`: Regression test: the whole picture in both eyes, and the game plays. Steam Frame through SteamVR; tested by Patola on 2026-12-20.
  - in `proton-renegade-11.0-20261211 plus this fix (test build)`: Meta Quest 3 through WiVRn 26.11 (xrizer 0.6): the game runs in VR, but the Quest controllers did nothing in it; the keyboard works. Regression checks with the same build on the Steam Frame through SteamVR: Quake VR (OpenGL) and Scanner Sombre (Direct3D 11) play as before. Tested by Patola on 2026-12-18.
  - in `proton-renegade-11.0-20261211 plus this fix (test build)`: Steam Frame through SteamVR: no launch options needed; the whole picture in both eyes at full resolution (6072x3036), and the game plays. Tested by Patola on 2026-12-18.

### Far Cry with the Far Cry VR mod

[Steam 13520](https://store.steampowered.com/app/13520/) · [the mod](https://farcryvr.de/) · [video: played in VR on the Steam Frame through SteamVR](https://youtu.be/5X1u0CssaOY)

- **Problem with Valve's Proton:** With the Far Cry VR mod, the game crashes as it starts in VR: its splash screen shows briefly, then it closes. With `PROTON_LOG=1` in the launch options it crashes even earlier, with a "Critical Exception" window (an access violation in the mod's `d3d9.dll`).
- **Cause:** Every frame, the mod hands OpenVR two overlay textures: its HUD, and a 3D view that stays hidden in menus. It creates the 3D texture only the first time it captures a 3D view, so until then it hands over texture data it never filled in, left over on its stack. Proton's vrclient reads the Vulkan handles in that data to translate them for Linux, faults, and its assertion aborts the game. The earlier crash with `PROTON_LOG=1` is a separate bug in the mod's own DXVK 2.2: it calls Wine's `__wine_dbg_output` with the wrong calling convention, which leaves 32-bit code's stack 4 bytes off after every DXVK log line. Proton turns DXVK's logging on only with `PROTON_LOG=1`. Upstream DXVK fixed this in 2.4.1; the mod's DXVK is older.
- **Fix:** Before translating a Vulkan overlay texture, Proton's vrclient checks that its four Vulkan handles are real: not null, readable, and starting with the Vulkan loader's magic value. Otherwise it refuses the texture with `VROverlayError_InvalidTexture`, as a VR runtime refuses an invalid texture, and logs it once. The hidden 3D overlay then simply gets no picture until the mod creates its texture. This is a general check for every game's overlay textures, not a special case for this mod. In `vrclient`: branch [`farcry-vr`](https://github.com/Patola/Proton/tree/farcry-vr).
- **Valve's report:** [ValveSoftware/Proton#715](https://github.com/ValveSoftware/Proton/issues/715). Valve's report for the game itself, from 2018. The VR mod's problems are not reported there.
- **Why it is here:** The fix was written with Claude, so it was not sent to Valve: Valve's LLM policy rules out LLM-written contributions to Proton. The mod's own repository is archived, so its bugs will not be fixed there either.
- **How to use it:** Install the mod by running its installer inside the game's Proton prefix. Steam starts the game's `Bin32/FarCry.exe`; to start the mod's `FarCryVR.exe` instead, use these launch options: `cmd=(%command%); cmd[-1]="${cmd[-1]%/*}/../FarCryVR.exe"; "${cmd[@]}"`. If you also want a Proton log, add `PROTON_LOG=1 DXVK_LOG_LEVEL=none` before `"${cmd[@]}"`: without `DXVK_LOG_LEVEL=none`, the mod's DXVK crashes at startup (see Cause). Use SteamVR: under WiVRn with xrizer the game runs, but the menu's laser pointer does nothing, so you can't start a game. The mod's menu relies on SteamVR's laser for 2D panels, which xrizer doesn't support yet.
- **Other games:** The check covers every game that hands OpenVR Vulkan overlay textures. Reports for other games are welcome: please [open an issue](https://github.com/Patola/Proton/issues) with a log from the launch options `PROTON_LOG=1 %command%`.
- **Credit:** Cláudio 'Patola' Sampaio, with Claude (Anthropic). The Far Cry VR mod is by Holger Frydrych: [farcryvr.de](https://farcryvr.de/).
- **Tested:**
  - in `proton-renegade-11.0-20261218 plus this fix (test build)`: Steam Frame through SteamVR: no crash; started a new game and played for 20 minutes with no problems. Tested by Patola on 2026-12-20.
  - in `proton-renegade-11.0-20261218 plus this fix (test build)`: Steam Frame through WiVRn (xrizer 0.6): no crash, the game reaches its menu in VR, but the menu's laser pointer does nothing, so no game could be started. Tested by Patola on 2026-12-20.
<!-- renegade-fixes:end -->


Installing
----------

1. Download the `.tar.xz` file of the latest [release][releases].
2. Extract it into `~/.steam/root/compatibilitytools.d/` (for Flatpak Steam,
   `~/.var/app/com.valvesoftware.Steam/data/Steam/compatibilitytools.d/`).
3. Restart Steam. In the game's **Properties → Compatibility**, tick "Force
   the use of a specific Steam Play compatibility tool" and choose the Proton
   Renegade version.
4. Check the game's section above for anything else it needs.


Credit and contributing
-----------------------

Every fix keeps its author's commits, with their name on them. Commits taken
from another repository record where they came from, and fixes written with
an LLM say so, in their commits and in the list above.

To propose a fix, open a pull request with it on a branch of its own, named
after the game. Say which game or mod it fixes, link Valve's report if there
is one, explain why the fix is not going into Valve's Proton, and describe
how you tested it. LLM-assisted fixes are welcome; say so in the commit, for
example with a `Co-Authored-By:` trailer. How Renegade is put together and
released is described in [renegade/README.md](renegade/README.md).

The rest of this file is Valve's Proton README, unchanged.

***

Introduction
------------

**Proton** is a tool for use with the Steam client which allows games which are
exclusive to Windows to run on the Linux operating system. It uses Wine to
facilitate this.

**Most users should use Proton provided by the Steam Client itself.** See
[this Steam Community post][steam-play-introduction] for more details.

The source code is provided to enable advanced users the ability to alter
Proton. For example, some users may wish to use a different version of Wine
with a particular title.

**The changelog** is available on [our wiki][changelog].

[steam-play-introduction]: https://steamcommunity.com/games/221410/announcements/detail/1696055855739350561
[changelog]: https://github.com/ValveSoftware/Proton/wiki/Changelog


Obtaining Proton sources
------------------------

Acquire Proton's source by cloning <https://github.com/ValveSoftware/Proton>
and checking out the branch you desire.

You can clone the latest Proton to your system with this command:

```bash
git clone --recurse-submodules https://github.com/ValveSoftware/Proton.git proton
```

Be sure to update submodules when switching between branches:

```bash
git checkout experimental_6.3
git submodule update --init --recursive
```

If you want to change any subcomponent, now is the time to do so. For
example, if you wish to make changes to Wine, you would apply them to the
`wine/` directory.


Building Proton
---------------

Most of Proton builds inside the [Proton SDK](docker/README.md) (a downstream
of [SteamRT SDK][steamrt-sdk]) container with very few dependencies on the host
side.

## Preparing the build environment

You need either a Docker or a Podman setup which Proton's build system uses
internally. You should never need to use either container engine manually unless
working on those parts of build system directly.

We highly recommend [the rootless Podman setup][rootless-podman]. Please refer
to your distribution's documentation for setup instructions (e.g. Arch
[Podman][arch-podman] / [Docker][arch-docker], Debian [Podman][debian-podman] /
[Docker][debian-docker]).

[steamrt-sdk]: https://gitlab.steamos.cloud/steamrt/steamrt4/sdk
[rootless-podman]: https://github.com/containers/podman/blob/main/docs/tutorials/rootless_tutorial.md
[arch-podman]: https://wiki.archlinux.org/title/Podman
[arch-docker]: https://wiki.archlinux.org/title/Docker
[debian-podman]: https://wiki.debian.org/Podman
[debian-docker]: https://wiki.debian.org/Docker


## The Easy Way

We provide a top-level Makefile which will execute most of the build commands
for you.

After checking out the repository and updating its submodules, assuming that
you have a working Docker or Podman setup, you can build and install Proton
with a simple:

```bash
make install
```

If your build system is missing dependencies, it will fail quickly with a clear
error message.

After the build finishes, you may need to restart the Steam client to see the
new Proton tool. The tool's name in the Steam client will be based on the
currently checked out branch of Proton. You can override this name using the
`build_name` variable.

See `make help` for other build targets and options.



## Manual building

### Configuring the build

```bash
mkdir ../build && cd ../build
../proton/configure.sh --enable-ccache --build-name=my_build
```

Running `configure.sh` will create a `Makefile` allowing you to build Proton.
The scripts checks if containers are functional and prompt you if any
host-side dependencies are missing. You should run the command from a
directory created specifically for your build.

The configuration script tries to discover a working Docker or Podman setup
to use, but you can force a compatible engine with
`--container-engine=<executable_name>`.

You can enable ccache with `--enable-cache` flag. This will mount your
`$CCACHE_DIR` or `$HOME/.ccache` inside the container.

`--proton-sdk-image=registry.gitlab.steamos.cloud/proton/soldier/sdk:<version>`
can be used to build with a custom version of the Proton SDK images.

Check `--help` for other configuration options.

NOTE: If **SELinux** is in use, the Proton build container may fail to access
your user's files. This is caused by [SELinux's filesystem
labels][selinux-labels]. You may pass the `--relabel-volumes` switch to
configure to cause the [container engine to relabel its
bind-mounts][bind-mounts] and allow access to those files from within the
container. This can be dangerous when used with system directories. Proceed
with caution and refer your container engine's manual.

[selinux-labels]: https://access.redhat.com/documentation/en-us/red_hat_enterprise_linux/6/html/security-enhanced_linux/sect-security-enhanced_linux-working_with_selinux-selinux_contexts_labeling_files
[bind-mounts]: https://docs.docker.com/storage/bind-mounts/


### Building

```
make
```

**Important make targets:**

`make install` - install Proton into your user's Steam directory, see the [install Proton
locally](#install-proton-locally) section for details.

`make redist` - create a redistribute build (`redist/`) that can be copied to
`~/.steam/root/compatibilitytools.d/`.

`make deploy` - create a deployment build (`deploy/`). This is what we use to
deploy Proton to Steam users via Steamworks.

`make module=<module> module` - build both 32- and 64-bit versions of the
specified wine module. This allows rapid iteration on one module. This target
is only useful after building Proton.

`make dxvk` / `make vkd3d-proton` - rebuild DXVK / vkd3d-proton.


### Figuring Out What Failed To Build

Proton build system invokes builds of many subprojects in parallel. If one
subprojects fails there can be thousands of lines printed by other sub-builds
before the top level exits. This can make the real reason of the build failing
hard to find.

Appending `2>&1 | tee build.log` will log the full build output to a `build.log`
file. Searching that file from the bottom up for occurrences of `Error` should
point to the right area. E.g.:

```
make 2>&1 | tee build.log
grep -n '] Error [0-9]' build.log
```

```
11220:make: *** [../Makefile.in:465: /builds/proton/proton/build-dir/.kaldi-i386-configure] Error 1
12427:make: *** [../Makefile.in:1323: deploy] Error 2
```


### Debug Builds

To prevent symbol stripping add `UNSTRIPPED_BUILD=1` to the `make`
invocation. This should be used only with a clean build directory.

E.g.:

```
mkdir ../debug-proton-build && cd ../debug-proton-build
../proton/configure.sh --enable-ccache --build-name=debug_build
make UNSTRIPPED_BUILD=1 install
```


### ARM64 Builds

You need an ARM64 build machine and pass `--target-arch=arm64` to `configure.sh`.

It's not possible to use the resulting builds in x86 Steam running via FEX.


Install Proton locally
----------------------

Steam ships with several versions of Proton, which games will use by default or
that you can select in Steam Settings' Steam Play page. Steam also supports
running games with local builds of Proton, which you can install on your
machine.

To install a local build of Proton into Steam, make a new directory in
`~/.steam/root/compatibilitytools.d/` with a tool name of your choosing and
place the directory containing your redistributable build under that path.

The `make install` target will perform this task for you, installing the
Proton build into the Steam folder for the current user. You will have to
restart the Steam client for it to pick up on a new tool.

A correct local tool installation should look similar to this:

```
compatibilitytools.d/my_proton/
├── compatibilitytool.vdf
├── filelock.py
├── LICENSE
├── proton
├── proton_dist.tar
├── toolmanifest.vdf
├── user_settings.sample.py
└── version
```

To enable your local build in Steam, go to the Steam Play section of the
Settings window. If the build was correctly installed, you should see
"proton-localbuild" in the drop-down list of compatibility tools.

Each component of this software is used under the terms of their licenses.
See the `LICENSE` files here, as well as the `LICENSE`, `COPYING`, etc files
in each submodule and directory for details. If you distribute a built
version of Proton to other users, you must adhere to the terms of these
licenses.


Debugging
---------

Proton builds have their symbols stripped by default. You can switch to
"debug" beta branch in Steam (search for Proton in your library,
Properties... -> BETAS -> select "debug") or build without stripping (see
[Debug Builds section](#debug-builds)).

The symbols are provided through the accompanying `.debug` files which may
need to be explicitly loaded by the debugging tools. For GDB there's a helper
script `wine/tools/gdbinit.py` (source it) that provides `load-symbol-files`
(or `lsf` for short) command which loads the symbols for all the mapped files.

For tips on debugging see [docs/DEBUGGING-LINUX.md](docs/DEBUGGING-LINUX.md)
and [docs/DEBUGGING-WINDOWS.md](docs/DEBUGGING-WINDOWS.md).


`compile_commands.json`
-----------------------

For use with [clangd](https://clangd.llvm.org/) LSP server and similar tooling.

Projects built using cmake or meson (e.g. vkd3d-proton) automatically come with
`compile_commands.json`. Wine also generates the file on its own via `makedep`.

Proton's build system collects all the `compile_commands.json` files in a build
subdirectory named `compile_commands/`.

The paths are translated to point to the real source (i.e. not the rsynced
copy). It still may depend on build directory for things like auto-generated
`config.h` though and for wine it may be beneficial to run `tools/make_requests`
in you source directories as those changes are not committed.

You can then configure your editor to use that file for clangd in a few ways:

1) directly - some editors/plugins allow you to specify the path to `compile_commands.json`
2) via `.clangd` file, e.g.
```bash
cd src/proton/wine/
cat > .clangd <<EOF
CompileFlags:
  CompilationDatabase: ../build/current-dev/compile_commands/wine-x86_64/
EOF
```
3) by symlinking:
```bash
ln -s ../build/current-dev/compile_commands/wine-x86_64/compile_commands.json .
```


Runtime Config Options
----------------------

Proton can be tuned at runtime to help certain games run. The Steam client sets
some options for known games using the `STEAM_COMPAT_CONFIG` variable.
You can override these options using the environment variables described below.

The best way to set these environment overrides for all games is by renaming
`user_settings.sample.py` to `user_settings.py` and modifying it appropriately.
This file is located in the Proton installation directory in your Steam library
(often `~/.steam/steam/steamapps/common/Proton #.#`).

If you want to change the runtime configuration for a specific game, you can
use the `Set Launch Options` setting in the game's `Properties` dialog in the
Steam client. Set the variable, followed by `%command%`. For example, input
"`PROTON_USE_WINED3D=1 %command%`" to use the OpenGL-based wined3d renderer
instead of the Vulkan-based DXVK renderer.

To enable an option, set the variable to a non-`0` value.  To disable an
option, set the variable to `0`. To use Steam's default configuration, do
not specify the variable at all.

All of the below are runtime options. They do not effect permanent changes to
the Wine prefix. Removing the option will revert to the previous behavior.

| Compat config string  | Environment Variable               | Description  |
| :-------------------- | :--------------------------------- | :----------- |
|                       | `PROTON_LOG`                       | Convenience method for dumping a useful debug log to `$PROTON_LOG_DIR/steam-$APPID.log`. Set to `1` to enable default logging, or set to a string to be appended to the default `WINEDEBUG` channels. |
|                       | `PROTON_LOG_DIR`                   | Output log files into the directory specified. Defaults to your home directory. |
|                       | `PROTON_WAIT_ATTACH`               | Wait for a debugger to attach to steam.exe before launching the game process. To attach to the game process at startup, debuggers should be set to follow child processes. |
|                       | `PROTON_CRASH_REPORT_DIR`          | Write crash logs into this directory. Does not clean up old logs, so may eat all your disk space eventually. |
| `wined3d`             | `PROTON_USE_WINED3D`               | Use OpenGL-based wined3d instead of Vulkan-based DXVK for d3d11, d3d10, and d3d9. |
| `nod3d11`             | `PROTON_NO_D3D11`                  | Disable `d3d11.dll`, for d3d11 games which can fall back to and run better with d3d9. |
| `nod3d10`             | `PROTON_NO_D3D10`                  | Disable `d3d10.dll` and `dxgi.dll`, for d3d10 games which can fall back to and run better with d3d9. |
| `dxvkd3d8`            | `PROTON_DXVK_D3D8`                 | Use DXVK's `d3d8.dll`. |
| `nofsync`             | `PROTON_NO_FSYNC`                  | Do not use futex-based in-process synchronization primitives. (Automatically disabled on systems with no `FUTEX_WAIT_MULTIPLE` support.) |
|                       | `PROTON_NO_NTSYNC`                 | Do not use ntsync. |
|                       | `HOST_LC_ALL`                      | Set value to a locale to override all other system locale settings for a game.  This variable should be used instead of `LC_ALL`. |
| `disablenvapi`        | `PROTON_DISABLE_NVAPI`             | Disable NVIDIA's NVAPI GPU support library. |
| `nativevulkanloader`  |                                    | Use the Vulkan loader shipped with the game instead of Proton's built-in Vulkan loader. This breaks VR support, but is required by a few games. |
| `forcelgadd`          | `PROTON_FORCE_LARGE_ADDRESS_AWARE` | Force Wine to enable the LARGE_ADDRESS_AWARE flag for all executables. Enabled by default. |
| `heapdelayfree`       | `PROTON_HEAP_DELAY_FREE`           | Delay freeing some memory, to work around application use-after-free bugs. |
| `gamedrive`           | `PROTON_SET_GAME_DRIVE`            | Create an S: drive which points to the Steam Library which contains the game. |
| `noforcelgadd`        |                                    | Disable forcelgadd. If both this and `forcelgadd` are set, enabled wins. |
| `oldglstr`            | `PROTON_OLD_GL_STRING`             | Set some driver overrides to limit the length of the GL extension string, for old games that crash on very long extension strings. |
| `vkd3dfl12`           |                                    | Force the Direct3D 12 feature level to 12, regardless of driver support. |
| `vkd3dbindlesstb`     |                                    | Put `force_bindless_texel_buffer` into `VKD3D_CONFIG`. |
| `nomfdxgiman`         | `WINE_DO_NOT_CREATE_DXGI_DEVICE_MANAGER` | Enable hack to work around video issues in some games due to incomplete IMFDXGIDeviceManager support. |
| `noopwr`              | `WINE_DISABLE_VULKAN_OPWR`               | Enable hack to disable Vulkan other process window rendering which sometimes causes issues on Wayland due to blit being one frame behind. |
| `hidenvgpu`           | `PROTON_HIDE_NVIDIA_GPU`           | Force Nvidia GPUs to always be reported as AMD GPUs. Some games require this if they depend on Windows-only Nvidia driver functionality. See also DXVK's nvapiHack config, which only affects reporting from Direct3D. |
|                       | `WINE_FULLSCREEN_INTEGER_SCALING`  | Enable integer scaling mode, to give sharp pixels when upscaling. |
|                       | `WINE_USE_KWIN_HACKS`              | Enable KDE-specific windowing hacks that may improve experience with KDE older than 6.4 on Wayland and KDE older than 6.6 on X11. |
| `cmdlineappend:`      |                                    | Append the string after the colon as an argument to the game command. May be specified more than once. Escape commas and backslashes with a backslash. |
| `xalia` or `noxalia`  | `PROTON_USE_XALIA`                 | Enable Xalia, a program that can add a gamepad UI for some keyboard/mouse interfaces, or set to 0 to disable. The default is to enable it dynamically based on window contents. |
| `fnad3d11`            | `FNA3D_FORCE_DRIVER=D3D11`         | Force FNA to use D3D11 for rendering. |
| `seccomp`             | `PROTON_USE_SECCOMP`               | **Note: Obsoleted in Proton 5.13.** In older versions, enable seccomp-bpf filter to emulate native syscalls, required for some DRM protections to work. |
| `d9vk`                | `PROTON_USE_D9VK`                  | **Note: Obsoleted in Proton 5.0.** In older versions, use Vulkan-based DXVK instead of OpenGL-based wined3d for d3d9. |
| `noesync`             | `PROTON_NO_ESYNC`                  | **Note: Obsoleted in Proton 11.0.** In older versions, do not use eventfd-based in-process synchronization primitives. |

<!-- Target:  GitHub Flavor Markdown.  To test locally:  pandoc -f markdown_github -t html README.md  -->
