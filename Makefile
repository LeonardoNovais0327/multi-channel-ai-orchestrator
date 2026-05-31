# Root Makefile delegating to local-develop/Makefile

up:
	$(MAKE) -C local-develop up

down:
	$(MAKE) -C local-develop down

migrate:
	$(MAKE) -C local-develop migrate

init:
	$(MAKE) -C local-develop init

apply:
	$(MAKE) -C local-develop apply

generate-env:
	$(MAKE) -C local-develop generate-env

serverless-offline:
	$(MAKE) -C local-develop serverless-offline

run:
	$(MAKE) -C local-develop run

run-test:
	$(MAKE) -C local-develop run-test

restart:
	$(MAKE) -C local-develop restart

rebuild-mcp:
	$(MAKE) -C local-develop rebuild-mcp

.PHONY: up down init apply generate-env serverless-offline run run-test restart migrate rebuild-mcp

