"""Entrypoint for the sandbox: publish PREDICTED.json to /output."""
import pathlib
import shutil


def main():
    here = pathlib.Path(__file__).resolve().parent
    for candidate in (here / "PREDICTED.json", pathlib.Path("/bot/PREDICTED.json"),
                      pathlib.Path.cwd() / "PREDICTED.json"):
        if candidate.exists():
            source = candidate
            break
    else:
        source = here / "PREDICTED.json"
    target = pathlib.Path("/output")
    target.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target / "PREDICTED.json")


if __name__ == "__main__":
    main()
