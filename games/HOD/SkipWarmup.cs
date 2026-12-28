using System;
using System.Collections.Generic;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class SkipWarmup {
    public static IEnumerable<string> TargetDLLs {
        get { yield return "Assembly-CSharp.dll"; }
    }

    // Match the exact no-argument instance call in the level loader.
    public static void Patch(AssemblyDefinition assembly) {
        Instruction match = null;
        foreach (var t in assembly.MainModule.GetTypes()) {
            if (t.FullName != "MP_LevelLoader/<loadLevels>d__82") continue;
            foreach (var m in t.Methods) {
                if (m.Name != "MoveNext" || !m.HasBody) continue;
                foreach (var i in m.Body.Instructions) {
                    var method = i.Operand as MethodReference;
                    if (i.OpCode != OpCodes.Callvirt || method == null ||
                        method.FullName != "System.Void UnityEngine.ShaderVariantCollection::WarmUp()") continue;
                    var field = i.Previous.Operand as FieldReference;
                    if (i.Previous.OpCode != OpCodes.Ldfld || field == null ||
                        field.FullName != "UnityEngine.ShaderVariantCollection MP_LevelToLoad::ShaderCollection") continue;
                    if (match != null) throw new InvalidOperationException("Multiple warmup sites");
                    match = i;
                }
            }
        }
        if (match == null) throw new InvalidOperationException("Unexpected game build");
        // Discard the instance reference, preserving the evaluation stack.
        match.OpCode = OpCodes.Pop;
        match.Operand = null;
        Console.WriteLine("[Touch2Aim] Skipped level loader ShaderVariantCollection.WarmUp in memory");
    }
}
