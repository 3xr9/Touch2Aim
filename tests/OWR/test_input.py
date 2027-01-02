from mono_build import run_model, tests

game = tests.parent / "src/games/OWR"
run_model("OWR", [tests / "OWR/Input.cs", game / "Aim.cs", game / "Touch2Aim.cs"])
