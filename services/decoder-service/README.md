# decoder-service

Consumes `features`, classifies grasp intent (LDA baseline, CNN stretch),
applies majority-vote smoothing, and publishes `intent`. Exposes REST config
and `/retrain`. See CLAUDE.md §4.4 and the Day 4 sprint entry. Not yet
implemented.
