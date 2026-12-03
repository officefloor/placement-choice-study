# R cross-check of the conditional logit

| Feature | Python | survival::clogit | mclogit | SE Python | SE survival |
|---|---|---|---|---|---|
| mass | 1.397081 | 1.397081 | 1.397081 | 0.161326 | 0.161326 |
| size | 0.415097 | 0.415097 | 0.415097 | 0.137825 | 0.137825 |
| home | 1.330063 | 1.330063 | 1.330063 | 0.472059 | 0.472059 |
| sinew | -0.369249 | -0.369249 | -0.369249 | 0.122586 | 0.122586 |

Largest difference: estimates 4.02e-09 (tolerance 0.0001), errors 1.95e-10 (tolerance 0.001). Pass: **yes**.
