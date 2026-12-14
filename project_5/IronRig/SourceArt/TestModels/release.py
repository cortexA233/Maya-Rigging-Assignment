"""Build a reproducible install archive and verify it in a new UE project (desktop Python)."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import mkdtemp
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PLUGIN = PROJECT / "Plugins/MeshToRig"
DEFAULT = r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"


def package(path):
    with ZipFile(path, "w") as archive:
        for file in sorted(PLUGIN.rglob("*")):
            rel = file.relative_to(PLUGIN.parent)
            if set(rel.parts) & {"Saved", "Intermediate", "__pycache__"}:
                continue
            if file.suffix in (".md", ".py", ".uplugin", ".uasset", ".png", ".svg", ".json"):
                data = file.read_bytes()
                if file.suffix == ".py":
                    compile(data, str(rel), "exec")
                archive.writestr(ZipInfo(rel.as_posix()), data, compress_type=ZIP_DEFLATED)


def editor(exe, project, phase, marker):
    log = project / (phase + ".log")
    command = [exe, str(project / "Check.uproject"), "-ExecutePythonScript=" + str(HERE / "release_ue.py"),
               "-unattended", "-nop4", "-NoSound", "-NoSplash", "-NoLiveCoding", "-NoAutoSave",
               "-nullrhi", "-culture=zh-Hans" if phase == "persist" else "-culture=en", "-stdout", "-FullStdOutLogOutput", "-abslog=" + str(log)]
    with (project / (phase + ".stdout")).open("wb") as stdout:
        result = subprocess.run(command, stdout=stdout, stderr=subprocess.STDOUT, timeout=1800)
    data = log.read_text("utf8", errors="replace")
    if result.returncode or marker not in data or "Traceback (most recent call last)" in data:
        raise RuntimeError(f"{phase} did not pass, inspect {log}")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--editor", default=DEFAULT)
    args = parser.parse_args()
    subprocess.run([sys.executable, str(HERE / "test_release_gate.py")], check=True)
    version = json.loads((PLUGIN / "MeshToRig.uplugin").read_text())["VersionName"]
    label = "MeshToRig-" + version
    project = Path(mkdtemp(prefix="MTR" + version.replace(".", "") + "_"))
    print(f"Testing {label} in {project}", flush=True)
    shutil.copyfile(PROJECT / "IronRig.uproject", project / "Check.uproject")
    shutil.copytree(PROJECT / "Content/Iron", project / "Content/Iron")
    for ini in (PROJECT / "Config").glob("Default*.ini"):
        (project / "Config").mkdir(exist_ok=True)
        shutil.copyfile(ini, project / "Config" / ini.name)
    shutil.copytree(PROJECT.parent / "assets/MeshToRig-FieldTest/GuideProfiles", project / "Config/MeshToRig")
    kit = project / (label + "-UE5.8.zip")
    package(kit)
    with ZipFile(kit) as archive:
        archive.extractall(project / "Plugins")
    log = editor(args.editor, project, "build", "MTRTEST RELEASE BUILT")
    reload_log = editor(args.editor, project, "reload", "MTRTEST RELOADED 14")
    persistence = editor(args.editor, project, "persist", "MTRTEST PERSISTENCE PASS")
    results = json.loads((project / "results.json").read_text())
    for row in results.values():
        del row["mesh"], row["source"]
    sweeps = sum(map(int, re.findall(r"MTRTEST CLEARANCE .*? samples=(\d+)", log)))
    isolation = log.count("MTRTEST ISOLATION PASS")
    if sweeps != 94 or isolation != 6 or "MTRTEST ACCEPTANCE PASS" not in log:
        raise RuntimeError("Missing release checks")
    report = dict(version=version, engine=re.search(r"MTRTEST ENGINE (.+)", log)[1],
                  zip_sha256=sha256(kit.read_bytes()).hexdigest(), models=results,
                  stress_poses=sum(r["poses"] for r in results.values()), clearance_samples=sweeps,
                  isolation_cases=isolation, reloaded=len(results), persistence_zh=True,
                  features=json.loads((project / "features.json").read_text()))
    out = PROJECT / "Saved" / label
    out.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(kit, out / kit.name)
    (out / "Acceptance.log").write_text(log + reload_log + persistence, encoding="utf8")
    (out / "validation.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8")
    print("PASS", out, report["zip_sha256"])


if __name__ == "__main__":
    main()
