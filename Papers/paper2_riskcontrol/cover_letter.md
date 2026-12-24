# Cover letter — Reliability Engineering & System Safety

Dear Editor,

Please consider the enclosed manuscript, *When to Say Reinspect: Risk-Controlled Three-Way
Decisions for Optical--Sonar Damage Detection under Water-Condition Shift*, for publication
in *Reliability Engineering & System Safety*.

The paper is about a decision an inspection system is asked to make every day and currently
makes without evidence: when it reports that a submerged surface is clear, what is the
probability that it missed damage? We formulate the answer as a guarantee on the
missed-damage rate over the set of surfaces the system clears, expressed as a three-way
decisions — damage, no damage, reinspect — where abstention is an operational outcome with a
cost rather than a failure. Two results will interest your readers.

The first is positive and quantitative. A simultaneous finite-sample certificate over the
cleared set can be computed from a calibration sample, and we report the sample size at which
it becomes attainable: at a five per cent target, one thousand regions certify nothing,
five thousand buy 19.5 per cent coverage, and twenty thousand buy 30.1 per cent. We then
apply the same procedure to the scores of a trained optical--acoustic detector on ten
thousand held-out scenes and find the bound holds where it fires — 8.4 per cent realised
against a ten per cent target — with coverage again limited by the annotation budget rather
than by the network.

The second is a boundary result, and it is the reason the paper is submitted here rather than
to a computer-vision venue. Covariate reweighting corrects the *estimate* of a shifted risk
(0.078 against a truth of 0.075) but cannot repair a change in the score--label mechanism: when
turbidity degrades the defect signal while intact surface is unchanged, both the plain and the
weighted rule certify a threshold that clears most of the surface and misses over a third of
its defects. A guarantee that fails silently in turbid water is worse than none, because it
invites an owner to trust a cleared surface. We therefore pair the bound with a shift detector
and report its operating characteristic honestly: at 1,200 regions and four covariate bins it
finds the mechanism change in eight of eight seeds at a false-positive rate of one in eight,
and no better configuration was found.

We are explicit about what is not claimed. The guarantees are validated where the truth is
known — on score distributions with known parameters and on a detector trained on physically
rendered pairs — and not on field captures; a Limitations section states the consequences for
anyone reading coverage figures as an operational promise. Every table is reproducible from
stored artefacts with the released code, and the rendered benchmark is released with it.

The manuscript is original, has not been published elsewhere, and is not under consideration
by another journal. The author has no competing interests to declare.

Yours sincerely,

M. H. S.
Department of [ ], University of [ ]
[email]
