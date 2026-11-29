#!/usr/bin/env bash
# Step 01: the environment. Python (.venv), the pinned tools (OfficeFloorSlim, CK, PMD, the sampler,
# RefactoringMiner), the instrument compiled, R with survival and mclogit; versions recorded.
#   ./step01_setup.sh
set -euo pipefail
cd "$(dirname "$0")"
./setup.sh
mkdir -p results
{
  echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "java: $(java -version 2>&1 | head -1)"
  echo "python: $(.venv/bin/python --version)"
  R_LIBS_USER="$PWD/lib/R" Rscript -e '.libPaths(c(Sys.getenv("R_LIBS_USER"), .libPaths())); cat("R:", R.version.string, "\n"); for (p in c("survival", "mclogit")) cat(p, ": ", as.character(packageVersion(p)), "\n", sep = "")'
  echo "officefloorslim: $(sha256sum lib/officefloorslim.jar | cut -d' ' -f1)"
  echo "ck: $(sha256sum lib/ck.jar | cut -d' ' -f1)"
  echo "pmd: $(lib/pmd/bin/pmd --version 2>/dev/null | head -1)"
  echo "sampler: $(lib/sampler/bin/open-source-repository-sampler --version)"
} > results/versions.txt
cat results/versions.txt
.venv/bin/python -m placement_choice.nextstep 01
