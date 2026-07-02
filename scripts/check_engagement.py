import json
import sys
import urllib.request
from collections import Counter

data = json.loads(urllib.request.urlopen("http://localhost:8000/api/jobs/engagement/preview").read())
counts = Counter(e["trigger_type"] for e in data["events"])
for k, v in sorted(counts.items()):
    print(f"{k}: {v}")
print(f"Total: {data['total_events']}")
