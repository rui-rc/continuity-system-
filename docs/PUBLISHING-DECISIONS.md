# Publishing Decisions

## Included

Public candidate areas are being assembled from the latest local workspace implementation:
- continuity / recall design docs
- recall gating and bundle logic
- governed write-intent interpretation and proposal flow
- minimal examples showing task / daily / proposal layering

## Excluded

The following are intentionally excluded from the public repository:
- real long-term memory files
- user profile and local tool notes
- local workspace control files
- absolute local paths
- runtime logs, shadow logs, trial logs
- private tasks, research material, temporary analysis outputs
- channel/account/provider-specific messaging details

## Needs rewriting before publish

- internal handover-style docs
- docs that mention exact local paths like `C:\Users\...`
- docs that expose real storage filenames as if they are required public API
- docs that describe private trial operations instead of public architecture

## Source-of-truth rule

When the exported zip and the local workspace differ, publish from the current local workspace after sanitization.
