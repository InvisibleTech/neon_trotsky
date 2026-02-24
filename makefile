.PHONY: neon-setup

neon-setup:
	@uv run python ./src/neon_snakes.py
	@. ./.neon_env && echo "Ready to use branch: $$NEON_DB_BRANCH"
