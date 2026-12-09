# Tool arm (eca main 5): the right robotic arm turns into a rotary drill

`pac_event tool 2` shows it, `pac_event tool 0` hides it. Built for the Ethics Assistant (female_04) with the netrunner vambraces of eca main 3/4.

Timeline (seconds after the toggle): 0.0 the exo-frame grows into place around the vambrace, servo whir, the arm comes up and the hand closes (stance animation, arm bones only,
so walking keeps working) - 0.45 the two armour shells swing open like gull wings, brass PHX gears rise and turn, the core lights up in the netrunner theme colour (same `nr_theme`
proxy expression as the vambrace glow) - 0.85 the finned barrel slides out over the fist (a `bone2` with ScaleChildren folds the hand away inside it), braced by two hydraulic piston
rods - 1.45 the fluted drill bit extends, 1.75 spin-up, from 2.55 a steady whir, sparks and a slight vibration. Sounds are built-in HL2 files (legacy `sound` parts under `timerx`
events): no audio hosting.

Files: `obj/tool/tool_{frame,glow,shell_l,shell_r,barrel,rods,drill}_v1.obj` (bone-local to "right forearm", own procedural geometry, every file < 1 MiB, non-degenerate uvs),
`outfits/tool_arm/tool_arm_ethics.txt` (standalone copy). Stock models: `models/mechanics/gears2/gear_12t1.mdl`, `gear_18t1.mdl`, `models/hunter/misc/sphere025x025.mdl`.

    python tool_arm.py geom      # OBJ files into ./stage_tool/obj/tool (design turned about the forearm so the machinery faces up in the held pose)
    python tool_render.py 0.6 3  # CPU previews of the written files at those times (pac placement: Position, Angles, AngleOffset, Size from the evaluated proxy expressions)
    python tool_build.py         # eca main 5 = eca main 4 minus the thriller and guitar roots + this root; cost-window / banned-class checks; copies the OBJ files into obj/tool

Server facts used (re-extracted from the server's pac build, workshop 2390614747 `temp.gma`, with `extract_pac3b.py`): legacy `sound` part (Sound path, Loop, MinPitch == MaxPitch
-> pitch = Pitch x 255, stops on hide), `bone2` HideMesh / ScaleChildren / Size, `particles`, model2 AngleOffset (spins about the model's own axis after Angles), proxies compile
as a Lua chunk. Change a mesh -> bump VER in tool_arm.py (urls are cached by name).
