# R cross-check of the conditional logit

| Feature | Python | survival::clogit | mclogit | SE Python | SE survival |
|---|---|---|---|---|---|
| mass | 1.513568 | 1.513568 | 1.513568 | 0.165158 | 0.165158 |
| size | 0.405348 | 0.405348 | 0.405348 | 0.140079 | 0.140079 |
| handler | 0.877242 | 0.877242 | 0.877242 | 0.206883 | 0.206883 |
| home | 1.115013 | 1.115013 | 1.115013 | 0.532417 | 0.532417 |
| sinew | -0.605102 | -0.605102 | -0.605102 | 0.162942 | 0.162942 |

Largest difference: estimates 6.68e-09 (tolerance 0.0001), errors 6.03e-13 (tolerance 0.001). Pass: **yes**.
