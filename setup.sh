#!/usr/bin/env bash
# The environment, every tool at its pin. Called by step01_setup.sh; safe to run again.
#   - Python: .venv from requirements.txt (exact pins)
#   - OfficeFloorSlim 0.5.4 (SinewSlim 0.2.4): the parser the instrument is built on (sha256-checked)
#   - CK 0.7.0 (sha256-checked) and PMD 7.27.0: coupling, cohesion, GodClass (the quality metrics)
#   - open-source-repository-sampler 0.4.0, in its own environment: draws and clones the histories
#   - RefactoringMiner 3.0.4 (refactor/, Maven): moved and renamed code set apart from new code
#   - the instrument (instrument/Pull.java), compiled for Java 17
#   - R with survival and mclogit: the cross-check of the conditional logit
# The jars are the same files placement-gravity-study pinned; where that study's copies are present
# and match the pin they are copied rather than downloaded.
set -euo pipefail
cd "$(dirname "$0")"
PRED="${PLACEMENT_GRAVITY:-$HOME/placement-gravity-study}"

command -v java >/dev/null || { echo "ERROR: a JDK 17+ is needed (sudo apt install openjdk-17-jdk)" >&2; exit 1; }
command -v mvn >/dev/null || { echo "ERROR: Maven is needed (sudo apt install maven)" >&2; exit 1; }
java -version 2>&1 | head -1

# stage NAME EXPECTED CMD ...: say when it starts and roughly how long a first install takes (much less
# when already at its pin), a line a minute while it runs, and its time at the end.
stage() {
  local name="$1" expect="$2" start rc beat
  shift 2
  start=$(date +%s)
  echo "[$(date +%H:%M:%S)] setup: $name ... (a first install takes roughly $expect, finish ~$(date -d "+${expect%%[!0-9]*} min" +%H:%M 2>/dev/null || echo ?); much less when already in place)" >&2
  ( while sleep 60; do echo "[$(date +%H:%M:%S)] setup: $name still running, $(( ($(date +%s) - start) / 60 ))m elapsed (roughly $expect on a first install)" >&2; done ) &
  beat=$!
  if "$@"; then rc=0; else rc=$?; fi
  kill "$beat" 2>/dev/null; wait "$beat" 2>/dev/null || true
  echo "[$(date +%H:%M:%S)] setup: $name: $(( $(date +%s) - start ))s$([ $rc -eq 0 ] || echo " (FAILED)")" >&2
  return $rc
}

python_env() { [ -x .venv/bin/python ] || python3 -m venv .venv; .venv/bin/pip install --quiet -r requirements.txt; }
stage "Python packages (.venv)" "3 min" python_env

mkdir -p lib

# fetch NAME URL SHA: the file lib/NAME at the pin, copied from the predecessor or downloaded
fetch() {
  local name="$1" url="$2" sha="$3" dest="lib/$1"
  if [ -f "$dest" ] && echo "$sha  $dest" | sha256sum --check --quiet - 2>/dev/null; then return; fi
  if [ -f "$PRED/lib/$name" ] && echo "$sha  $PRED/lib/$name" | sha256sum --check --quiet - 2>/dev/null; then
    cp "$PRED/lib/$name" "$dest"
  else
    curl --fail --location --silent --show-error -o "$dest" "$url"
  fi
  echo "$sha  $dest" | sha256sum --check --quiet - || { rm -f "$dest"; echo "ERROR: $dest is not the pinned file" >&2; exit 1; }
}
jars() {
fetch officefloorslim.jar \
  "https://github.com/officefloor/OfficeFloorSlim/releases/download/v0.5.4/officefloorslim.jar" \
  34df911cc689e002008eb2046d1e78fd97c1544c25557d20bdad5b6c62e434bf
fetch ck.jar \
  "https://repo1.maven.org/maven2/com/github/mauricioaniche/ck/0.7.0/ck-0.7.0-jar-with-dependencies.jar" \
  2ddfdc275b6b59c2033e03253c4fec511c338fe494a10b70f651bc039a72c74d
}
stage "OfficeFloorSlim and CK jars" "1 min" jars

PMD_VERSION="7.27.0"
pmd_install() {
if ! lib/pmd/bin/pmd --version 2>/dev/null | grep -q "PMD $PMD_VERSION"; then
  rm -rf lib/pmd "lib/pmd-bin-$PMD_VERSION"
  curl --fail --location --silent --show-error -o lib/pmd-dist.zip \
    "https://github.com/pmd/pmd/releases/download/pmd_releases/${PMD_VERSION}/pmd-dist-${PMD_VERSION}-bin.zip"
  (cd lib && unzip -q pmd-dist.zip && mv "pmd-bin-$PMD_VERSION" pmd && rm pmd-dist.zip)
fi
}
stage "PMD $PMD_VERSION" "1 min" pmd_install
lib/pmd/bin/pmd --version | grep -q "PMD $PMD_VERSION" || { echo "ERROR: PMD $PMD_VERSION did not install" >&2; exit 1; }

SAMPLER_VERSION="0.4.0"
sampler_install() {
if ! lib/sampler/bin/open-source-repository-sampler --version 2>/dev/null | grep -q " $SAMPLER_VERSION "; then
  rm -rf lib/sampler
  python3 -m venv lib/sampler
  lib/sampler/bin/pip install --quiet "open-source-repository-sampler==$SAMPLER_VERSION"
fi
}
stage "the sampler $SAMPLER_VERSION" "2 min" sampler_install

stage "RefactoringMiner (Maven build)" "5 min" bash -c 'cd refactor && mvn -q -DskipTests package'

mkdir -p instrument/classes
stage "the instrument (javac)" "1 min" javac --release 17 -nowarn -d instrument/classes -cp lib/officefloorslim.jar instrument/Pull.java

if ! command -v Rscript >/dev/null; then
  echo "ERROR: R is needed for the cross-check (sudo apt install r-base)" >&2; exit 1
fi
mkdir -p lib/R
stage "R packages (survival, mclogit, jsonlite)" "15 min" env R_LIBS_USER="$PWD/lib/R" Rscript -e '
  lib <- Sys.getenv("R_LIBS_USER"); .libPaths(c(lib, .libPaths()))
  for (p in c("survival", "mclogit", "jsonlite"))
    if (!requireNamespace(p, quietly = TRUE))
      install.packages(p, lib = lib, repos = "https://cloud.r-project.org", quiet = TRUE)
  # a failed package is tried once more with its output shown (quiet hides why it failed)
  for (p in c("survival", "mclogit", "jsonlite"))
    if (!requireNamespace(p, quietly = TRUE)) {
      message("retrying ", p, " with output shown")
      install.packages(p, lib = lib, repos = "https://cloud.r-project.org")
    }
  for (p in c("survival", "mclogit", "jsonlite"))
    if (!requireNamespace(p, quietly = TRUE)) stop("R package did not install: ", p)'
