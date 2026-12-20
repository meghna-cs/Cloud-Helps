"""Offline smoke check using disposable SQLite and the Lambda adapter."""
import os
import tempfile
import json
import yaml

with tempfile.TemporaryDirectory() as folder:
    os.environ.update(STORAGE="sqlite", LOCAL_DB=folder+"/test.db")
    from backend.app import execute, Entry, Shelter, Run, Change, HTTPException, handler
    from uuid import uuid4

    def add(kind, record):
        return execute(kind, str(record.id), record)

    def reject(*args):
        try:
            execute(*args)
        except HTTPException as e:
            assert e.status_code == 409
            return
        raise AssertionError(args)

    donation = Entry(id=uuid4(), name="Club", quantity=10)
    for _ in range(2):
        add("donations", donation)
    assert execute()["stock"]["available"] == 10
    for n, bad in [(15,11),(6,7)]:
        site = Shelter(id=uuid4(), name="Home", location="Park", quantity=n)
        add("shelters", site)
        run = Run(id=uuid4(), name="Sam", shelter=site.id, quantity=bad)
        reject("deliveries", str(run.id), run)
    run.quantity = 5
    key = add("deliveries", run)["id"]
    add("deliveries", run)
    done = Change(status="Delivered")
    reject("update", key, done)
    execute("update", key, Change(status="In Transit"))
    assert execute()["stock"]["allocated"] == 5
    for _ in range(2):
        execute("update", key, done)
    event = dict(version="2.0", rawQueryString="", headers={}, requestContext={
        "http":{"method":"GET","path":"/api","sourceIp":"127.0.0.1"}})
    state = json.loads(handler(event, {})["body"])
    stock = state["stock"]
    assert [stock[k] for k in ("donated","available","allocated","delivered")] == [10,5,0,5]
    s = next(x for x in state["shelters"] if x["id"] == str(site.id))
    assert (s["remaining"],s["allocated"],s["delivered"]) == (1,0,5)
    with open("template.yaml") as f:
        props = yaml.safe_load(f)["Resources"]["Backend"]["Properties"]
        assert props["Environment"]["Variables"]["STORAGE"] == "dynamodb"
        assert props["Handler"] == "app.handler"
    with open("amplify.yml") as f:
        assert yaml.safe_load(f)["frontend"]["artifacts"]["baseDirectory"] == "dist"
    print("Workflow, Lambda adapter and YAML checks passed")
