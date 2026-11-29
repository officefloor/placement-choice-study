# placement-choice-study

What decides where an agent puts new code, and what makes it pile up into a black hole. Each
placement of new code is modelled as a choice among the classes of the codebase (McFadden's
conditional logit), with the forces that drive it measured directly: births of new classes, mass,
sinew, forcing and the loop between them. Two forms of the same application (Spring and
OfficeFloor) are compared on the same problems, and the forces are set against shape and other
code-quality metrics as forecasts.

- [`PLAN.md`](PLAN.md): the plan. **Draft, not registered.** The study runs in phases (§8): the
  scripted pipeline is built and tested, run on the exploratory data sets first, and only then is
  the plan tagged and the confirmatory data read. Every result comes from a script.
- [`labnotes/`](labnotes/): a lab note at each phase.
- [`exploration/petclinic/`](exploration/petclinic/): the post hoc exploration the hypotheses came
  from.
- Predecessor: [placement-gravity-study](../placement-gravity-study), whose measurement this study
  imports.
