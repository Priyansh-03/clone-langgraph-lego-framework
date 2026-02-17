# Troubleshooting Self-Hosted Langfuse

If your local setup isn't working, check these common issues.

## 1. "Authentication failed" (ClickHouse)
This happens when you change `CLICKHOUSE_PASSWORD` but the old volume persists.
**Fix:** Wipe the volume:
```bash
sudo docker-compose -f docker-compose-langfuse.yml down -v
sudo docker-compose -f docker-compose-langfuse.yml up -d
```
Or run `fix_langfuse.sh`.

## 2. "Operation not permitted" (ClickHouse)
If ClickHouse crashes immediately, check logs:
```bash
sudo docker logs legoresume_clickhouse_1
```
If you see `ulimit` errors, remove this section from `docker-compose-langfuse.yml`:
```yaml
    ulimits:
      nofile:
        soft: 262144
        hard: 262144
```

## 3. "Connection refused" (Server)
If `localhost:3000` is down, check server logs:
```bash
sudo docker logs legoresume_langfuse-server_1 --tail 50
```
- "Migration failed": Database needs reset (see #1).
- "Password not set": Update environment variables.

## 4. Reset Everything (Nuclear Option)
This deletes ALL data and starts fresh:
```bash
sudo docker-compose -f docker-compose-langfuse.yml down -v
sudo docker image prune -f
./setup_selfhosted_langfuse.sh
```
