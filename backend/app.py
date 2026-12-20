import json
import logging
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID

import boto3
from botocore.exceptions import ClientError
from fastapi import FastAPI, HTTPException
from mangum import Mangum
from pydantic import BaseModel, Field, StringConstraints

mode = os.environ["STORAGE"]
if mode not in ("sqlite", "dynamodb") or (os.getenv("AWS_LAMBDA_FUNCTION_NAME") and mode != "dynamodb"):
    raise RuntimeError("Set STORAGE to sqlite locally or dynamodb on Lambda")
if mode == "dynamodb":
    db = boto3.client("dynamodb")
    table = os.environ["TABLE"]
app = FastAPI()
handler = Mangum(app, lifespan="off")
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)]
Qty = Annotated[int, Field(strict=True, gt=0, le=1000000)]


class Entry(BaseModel):
    id: UUID
    name: Name
    quantity: Qty


class Shelter(Entry):
    location: Name


class Run(Entry):
    shelter: UUID


class Change(BaseModel):
    status: Literal["In Transit", "Delivered"]


def check(ok, message):
    if not ok:
        raise HTTPException(409, message)


def conflict():
    raise HTTPException(409, "Records changed. Refresh and try again.")


def mutate(rows, kind, key, data):
    stock = rows.setdefault("stock", dict(id="stock", version=0, donated=0, available=0,
                                          allocated=0, delivered=0))
    if not kind:
        result = dict(stock=stock, donations=[], shelters=[], deliveries=[])
        for row in sorted(rows.values(), key=lambda r: r.get("time", ""), reverse=True):
            if row != stock:
                result[row["kind"]].append(row)
        result["outstanding"] = sum(s["remaining"] > 0 for s in result["shelters"])
        return result, []
    now = datetime.now(timezone.utc).isoformat()
    changed = [stock]
    if kind == "update":
        row = rows.get(key)
        check(row and row["kind"] == "deliveries", "Delivery not found")
        if row["status"] == data.status:
            return row, []
        check((row["status"], data.status) in [("Allocated", "In Transit"), ("In Transit", "Delivered")],
              "Pick up first. Completed deliveries cannot be changed.")
        row.update(status=data.status, time=now)
        if data.status == "Delivered":
            site = rows[row["shelter"]]
            changed.append(site)
            for item in (stock, site):
                item["allocated"] -= row["quantity"]
                item["delivered"] += row["quantity"]
    else:
        fields = data.model_dump(mode="json")
        if key in rows:
            old = rows[key]
            check(old["kind"] == kind and all(old[k] == v for k, v in fields.items()),
                  "Request ID already used")
            return old, []
        row = dict(fields, kind=kind, time=now)
        n = data.quantity
        if kind == "donations":
            stock["donated"] += n
            stock["available"] += n
        elif kind == "shelters":
            row.update(allocated=0, delivered=0, remaining=n)
        else:
            site = rows.get(row["shelter"])
            check(site and site["kind"] == "shelters", "Select a shelter")
            check(n <= stock["available"], "Insufficient stock")
            check(n <= site["remaining"], "Quantity exceeds remaining need")
            stock["available"] -= n
            stock["allocated"] += n
            site["remaining"] -= n
            site["allocated"] += n
            changed.append(site)
            row.update(status="Allocated", destination=site["name"])
    stock["version"] += 1
    return row, changed + [row]


def execute(kind=None, key=None, data=None):
    try:
        if mode == "sqlite":
            with closing(sqlite3.connect(os.getenv("LOCAL_DB", "blanket.db"))) as conn, conn:
                conn.execute("BEGIN IMMEDIATE")
                conn.execute("CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, body TEXT)")
                result, writes = mutate({k: json.loads(v) for k, v in conn.execute("SELECT * FROM records")},
                                        kind, key, data)
                conn.executemany("INSERT OR REPLACE INTO records VALUES (?,?)",
                                 [(r["id"], json.dumps(r)) for r in writes])
                return result
        def version():
            item = db.get_item(TableName=table, Key={"id": {"S": "stock"}}, ConsistentRead=True)
            return int(item.get("Item", {}).get("rev", {}).get("N", 0))
        before = version()
        pages = db.get_paginator("scan").paginate(TableName=table, ConsistentRead=True)
        rows = {i["id"]["S"]: json.loads(i["body"]["S"]) for p in pages for i in p["Items"]}
        if version() != before:
            conflict()
        result, writes = mutate(rows, kind, key, data)
        tx = []
        for r in writes:
            item = {"id": {"S": r["id"]}, "body": {"S": json.dumps(r)}}
            put = dict(TableName=table, Item=item)
            if r["id"] == "stock":
                item["rev"] = {"N": str(before + 1)}
                put["ConditionExpression"] = "attribute_not_exists(id)"
                if before:
                    put.update(ConditionExpression="rev = :v", ExpressionAttributeValues={":v": {"N": str(before)}})
            tx.append({"Put": put})
        if tx:
            db.transact_write_items(TransactItems=tx)
        return result
    except HTTPException:
        raise
    except Exception as exc:
        logging.exception("Storage operation failed in %s", mode)
        if isinstance(exc, ClientError) and exc.response["Error"]["Code"] == "TransactionCanceledException":
            conflict()
        raise HTTPException(503, f"{mode} unavailable. Check server logs and table permissions.")


@app.get("/api")
def dashboard():
    return execute()


@app.post("/api/donations")
def donate(body: Entry):
    return execute("donations", str(body.id), body)


@app.post("/api/shelters")
def register(body: Shelter):
    return execute("shelters", str(body.id), body)


@app.post("/api/deliveries")
def allocate(body: Run):
    return execute("deliveries", str(body.id), body)


@app.patch("/api/deliveries/{key}")
def advance(key: UUID, body: Change):
    return execute("update", str(key), body)
