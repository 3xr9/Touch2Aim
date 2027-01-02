#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ ${1:-} == --steam ]]; then
    m=$(/usr/bin/python3 -B -c 'import sys; sys.path.insert(0,"../../games/HOD"); import steam_check; print(steam_check.game(sys.argv[1], installing=True))' "$2")
elif [[ ${1:-} == --hod2 || ${1:-} == --owr ]]; then
    m="$(/usr/bin/python3 -B gog.py "$1" --managed-dir "${@:2}")"
else
    m="$(/usr/bin/python3 -B gog.py --managed-dir "$@")"
fi
local_dir="$(/usr/bin/python3 -B -c 'import sys;sys.path.insert(0,"..");from layout import LOCAL;print(LOCAL)')"
core="$local_dir/runtime/HOD/Touch/BepInEx/core"
out="$local_dir/build/HOD"
if [[ ${1:-} == --steam ]]; then
    core="$local_dir/runtime/HOD/Steam/Touch/BepInEx/core"
    out="$out/Steam"
elif [[ ${1:-} == --hod2 ]]; then
    core="$local_dir/runtime/HOD2/Touch/BepInEx/core"
    out="$local_dir/build/HOD2"
elif [[ ${1:-} == --owr ]]; then
    core="$local_dir/runtime/OWR/Touch/BepInEx/core"
    out="$local_dir/build/OWR"
fi
if [[ -z ${MONO_ROOT:-} && -x "$local_dir/deps/mono/usr/bin/mono" ]]; then
    MONO_ROOT="$local_dir/deps/mono"
fi
if [[ -n ${MONO_ROOT:-} ]]; then
    lib="$MONO_ROOT/usr/lib/mono/4.5"
    export MONO_PATH="$lib:$core" MONO_CFG_DIR="$MONO_ROOT/etc" LD_LIBRARY_PATH="$MONO_ROOT/usr/lib:$MONO_ROOT/usr/lib/x86_64-linux-gnu"
    compiler=("$MONO_ROOT/usr/bin/mono" "$lib/mcs.exe")
else
    compiler=(mcs)
    lib=/usr/lib/mono/4.5
fi
mkdir -p "$out"
if [[ ${1:-} == --owr ]]; then
    "${compiler[@]}" -target:library -out:"$out/Touch2Aim.dll" \
        -r:"$lib/Facades/netstandard.dll" -r:"$core/BepInEx.dll" -r:"$core/0Harmony.dll" \
        -r:"$m/UnityEngine.CoreModule.dll" -r:"$m/UnityEngine.dll" \
        -r:"$m/Virtuallyz.dll" -r:"$m/Virtuallyz.VRShooter.dll" -r:"$m/Virtuallyz.OperationWolf.dll" \
        ../../games/OWR/*.cs
    exit 0
fi
if [[ ${1:-} == --hod2 ]]; then
    "${compiler[@]}" -target:library -out:"$out/Touch2Aim.dll" \
        -r:"$lib/Facades/netstandard.dll" -r:"$core/BepInEx.dll" -r:"$core/0Harmony.dll" \
        -r:"$m/Assembly-CSharp.dll" -r:"$m/UnityEngine.CoreModule.dll" -r:"$m/UnityEngine.dll" \
        -r:"$m/Unity.InputSystem.dll" -r:"$m/UnityEngine.UI.dll" \
        ../../games/HOD2/Touch2Aim.cs ../../games/HOD2/Menu.cs
    exit 0
fi
"${compiler[@]}" -target:library -out:"$out"/Touch2Aim.dll -r:"$m/Rewired_Core.dll" -r:"$lib/Facades/netstandard.dll" -r:"$core/BepInEx.dll" -r:"$core/0Harmony.dll" -r:"$m/Assembly-CSharp.dll" -r:"$m/UnityEngine.CoreModule.dll" -r:"$m/UnityEngine.dll" -r:"$m/UnityEngine.InputLegacyModule.dll" -r:"$m/UnityEngine.UI.dll" ../../games/HOD/Touch2Aim.cs
"${compiler[@]}" -target:library -out:"$out"/SkipWarmup.dll -r:"$core/Mono.Cecil.dll" ../../games/HOD/SkipWarmup.cs
