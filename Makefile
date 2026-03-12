# ── Benchmark ─────────────────────────────────────────────────────────────────
BENCH_DIR   := benchmark
RESULTS_DIR := $(BENCH_DIR)/results

.PHONY: bench-charts bench-clean

## bench-charts: regenerate charts + HTML from existing trace JSON files
bench-charts: | $(RESULTS_DIR)
	python $(BENCH_DIR)/charts.py $(RESULTS_DIR)

## bench-clean: remove all benchmark results
bench-clean:
	rm -rf $(RESULTS_DIR)

$(RESULTS_DIR):
	mkdir -p $(RESULTS_DIR)
