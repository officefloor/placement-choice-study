# The R cross-check of the conditional logit (PLAN.md §8.2): the same long data, fitted by
# survival::clogit and mclogit::mclogit, written beside the Python fit for comparison.
#   Rscript R/crosscheck.R DATA.csv OUT.json
# DATA.csv: unit, cluster, chosen (0/1), then one column per feature.
args <- commandArgs(trailingOnly = TRUE)
.libPaths(c(file.path(getwd(), "lib", "R"), .libPaths()))
suppressPackageStartupMessages({ library(survival); library(mclogit); library(jsonlite) })
d <- read.csv(args[1])
feats <- setdiff(names(d), c("unit", "cluster", "chosen"))
f <- as.formula(paste("chosen ~", paste(feats, collapse = " + "), "+ strata(unit)"))
cl <- clogit(f, data = d, method = "exact")
se_robust <- sqrt(diag(vcov(clogit(update(f, . ~ . + cluster(cluster)), data = d, method = "efron"))))
fm <- as.formula(paste("cbind(chosen, unit) ~", paste(feats, collapse = " + ")))
mc <- mclogit(fm, data = d, control = mclogit.control(trace = FALSE))
out <- list(
  features = feats,
  survival = list(beta = unname(coef(cl)), se = unname(sqrt(diag(vcov(cl)))), se_robust = unname(se_robust),
                  loglik = cl$loglik[2]),
  mclogit = list(beta = unname(coef(mc)[feats]), se = unname(sqrt(diag(vcov(mc)))[feats])),
  versions = list(R = R.version.string, survival = as.character(packageVersion("survival")),
                  mclogit = as.character(packageVersion("mclogit"))))
write_json(out, args[2], auto_unbox = TRUE, digits = 12, pretty = TRUE)
