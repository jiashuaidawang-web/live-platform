import json
from urllib.request import urlopen

for port, name in [(8080,"server"), (8081,"control"), (8082,"im")]:
    with urlopen(f"http://127.0.0.1:{port}/health",timeout=3) as res:
        data=json.load(res)
        assert data == {"service":"live-"+name,"status":"UP","stage":"scaffold"},data
        print(data)
