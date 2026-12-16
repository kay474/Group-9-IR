"""Download the Cranfield collection, in case you lost your copy.

Information Retrieval, Tangu Achilis Shey Dor, NAHPI 2026/2027.

    python get_cranfield.py

It fetches cran.tar.gz from the University of Glasgow IR resources page, checks
it against the SHA-256 below, and writes cran.all.1400, cran.qry, cranqrel and
cranqrel.readme into this folder. Nothing else is downloaded or installed.

The files on the LMS came from exactly this archive, so you do not need this
script unless your copy is missing or verify_data.py reports a changed file.
No internet in the lab? Copy the four files from a classmate and run
verify_data.py: if the checksums match, the copy is good.
"""

import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
URL = "https://ir.dcs.gla.ac.uk/resources/test_collections/cran/cran.tar.gz"
ARCHIVE_SHA256 = "8c48a8412e4a7e6e0dd5af99c959f8d75fdf88135602adc1a56aa22770652d64"
WANTED = ["cran.all.1400", "cran.qry", "cranqrel", "cranqrel.readme"]


def main():
    print(f"downloading {URL}")
    try:
        with urllib.request.urlopen(URL, timeout=120) as response:
            blob = response.read()
    except Exception as error:                     # noqa: BLE001 - keep it simple
        print(f"download failed: {error}")
        print("Ask for the files on the LMS or from a classmate instead.")
        sys.exit(1)

    digest = hashlib.sha256(blob).hexdigest()
    print(f"{len(blob)} bytes, sha256 {digest}")
    if digest != ARCHIVE_SHA256:
        print("CHECKSUM MISMATCH: this is not the archive the course uses.")
        print(f"expected {ARCHIVE_SHA256}")
        print("Nothing was written. Report this to the lecturer.")
        sys.exit(1)

    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tar:
        for name in WANTED:
            member = tar.getmember(name)
            if not member.isfile():
                print(f"unexpected entry in the archive: {name}")
                sys.exit(1)
            extracted = tar.extractfile(member)
            if extracted is None:
                print(f"could not read {name} from the archive")
                sys.exit(1)
            (HERE / name).write_bytes(extracted.read())
            print(f"wrote {name}")

    print()
    print("Now run:  python verify_data.py")


if __name__ == "__main__":
    main()
