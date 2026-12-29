from mono_build import run_model, tests

game = tests.parent / "src/games/HOD2"
run_model("HOD2", [tests / "HOD2/Hod2Input.cs", game / "Touch2Aim.cs", game / "Menu.cs"])
