from sdk.cn2_nanocore.client import NanoCoreClient

def dummy_work():
    import time
    time.sleep(0.1)  # simulate work

def main():
    # (a) bounded 24/7 worker execution under a strict RAM ceiling
    client = NanoCoreClient(
        max_rss_bytes=6 * 1024 * 1024,      # 6 GB RAM ceiling
        max_as_bytes=128 * 1024 * 1024,     # 128 GB address space
        budget_microcredits=1000,
        idle_timeout_ms=5000,
    )
    client.run_daemon(dummy_work)  # worker will hibernate when idle

    # (b) adaptive inference with usage reporting
    client = NanoCoreClient()
    result = client.infer({"prompt": "Hello world"})
    meter = client.usage_report()
    print("Inference result:", result)
    print("Usage meter:", meter)

if __name__ == "__main__":
    main()