# FleetMargin v0.1.0

Check whether a planned SageMaker deployment update fits a stated capacity budget when the old and new instance groups overlap. The report shows counts per instance type before the update, during overlap, and afterward. It separates a missing quota from an actual shortfall.

```sh
python fleetmargin.py example.json
python -m unittest -q
```

Python 3.10+, no dependencies. Enter a declared region, exact [AWS JumpStart model and version](https://docs.aws.amazon.com/sagemaker/latest/dg/deploy-jumpstart-model.html), current fleet counts (blue), requested replacement counts (green), other capacity sharing the same quota, and stated limits. The example's busy type peaks at six instances with a declared limit of five; another type has no limit supplied. Exit 0 means the modeled counts fit supplied limits, 1 means there are review findings, and 2 means invalid input. Input limit is 1 MiB, with at most 128 instance types per group and integer counts.

The overlap scenario follows [SageMaker's blue/green model](https://docs.aws.amazon.com/sagemaker/latest/dg/deployment-guardrails-blue-green.html), where the old fleet remains while new capacity is provisioned. Adding both declared fleets is a conservative overlap check, not an AWS reservation, exact billing estimate or runtime prediction. The software does not validate live model compatibility, hardware availability, service quotas, policy, autoscaling or entitlement. It does not make requests or deploy. The example uses illustrative instance counts and limits.

**DS-CAP-06-10, Amazon SageMaker JumpStart deployment**: initial offline deployment capacity review. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. MIT.
