"""Build the test-set submission folder from the Gemma test run (babel/run_test.sbatch).

    system_output_1.json  LG     one sentence, never refuse
    system_output_2.json  Gemma router between G and LG
    system_output_3.json  G      short answer, never refuse

Each file is {"<id>": "<answer>", ...} for every test question (no andrewid field). Checks that every question has
a non-empty answer, then zips dongyix/ into dongyix.zip (report.pdf is never included).

Usage:  python -m src.make_system_outputs --questions hw2-public/test_questions.json
        python -m src.make_system_outputs --questions hw2-public/test_set_day_3.json --run outputs/test_day3_gemma27b
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--run", default="outputs/test_gemma27b", help="output folder of babel/run_test.sbatch")
    ap.add_argument("--andrewid", default="dongyix")
    args = ap.parse_args()
    RUN = ROOT / args.run

    ids = [str(q["id"]) for q in json.load(open(args.questions))]
    routed = RUN / "routed"
    subprocess.run(["python3", "-m", "src.route_answers", "--short", str(RUN / "G" / "answers.json"),
                    "--long", str(RUN / "LG" / "answers.json"), "--questions", args.questions, "--router", "llm",
                    "--labels", str(RUN / "route" / "answers.json"), "--out", str(routed)], check=True, cwd=ROOT)

    folder = ROOT / args.andrewid
    out = folder / "system_outputs"
    out.mkdir(parents=True, exist_ok=True)
    for n, src in [(1, RUN / "LG"), (2, routed), (3, RUN / "G")]:
        answers = json.load(open(src / "answers.json"))
        missing = [i for i in ids if not str(answers.get(i, "")).strip()]
        if missing:
            raise SystemExit(f"system_output_{n}: {len(missing)} questions without an answer, e.g. {missing[:5]}")
        json.dump({i: answers[i] for i in ids}, open(out / f"system_output_{n}.json", "w"), ensure_ascii=False, indent=1)
        print(f"system_output_{n}.json: {len(ids)} answers from {src.relative_to(ROOT)}")

    if not (folder / "github.txt").read_text().startswith("https://"):
        print("WARNING: github.txt does not hold a repository URL yet")
    shutil.copy(ROOT / "README.md", folder / "README.md")
    zip_path = ROOT / f"{args.andrewid}.zip"
    zip_path.unlink(missing_ok=True)
    subprocess.run(["zip", "-qr", zip_path.name, args.andrewid, "-x", "*.DS_Store", "*/report.pdf"], check=True, cwd=ROOT)
    print(f"wrote {zip_path.name}")


if __name__ == "__main__":
    main()
