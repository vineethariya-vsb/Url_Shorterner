"""DynamoDB on AWS; in-memory when LINKS_TABLE is not set (local demo and tests)."""
import os, uuid


class MemoryStorage:
    def __init__(self):
        self.links, self.clicks = {}, {}

    def put_link(self, item):
        if item["code"] in self.links:
            return False
        self.links[item["code"]] = item
        return True

    def get_link(self, code):
        return self.links.get(code)

    def add_click(self, code, click):
        self.clicks.setdefault(code, []).append(click)

    def get_clicks(self, code):
        return self.clicks.get(code, [])


class DynamoStorage:
    def __init__(self):
        import boto3
        db = boto3.resource("dynamodb")
        self.links = db.Table(os.environ["LINKS_TABLE"])
        self.clicks = db.Table(os.environ["CLICKS_TABLE"])

    def put_link(self, item):
        from botocore.exceptions import ClientError
        try:
            self.links.put_item(Item=item, ConditionExpression="attribute_not_exists(code)")
            return True
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

    def get_link(self, code):
        item = self.links.get_item(Key={"code": code}).get("Item")
        if item:  # DynamoDB returns Decimal, which json cannot serialise
            for k in ("created_at", "expires_at"):
                if k in item:
                    item[k] = int(item[k])
        return item

    def add_click(self, code, click):
        self.clicks.put_item(Item={"code": code, "sk": f'{click["time"]}#{uuid.uuid4().hex}', **click})

    def get_clicks(self, code):
        from boto3.dynamodb.conditions import Key
        args = {"KeyConditionExpression": Key("code").eq(code)}
        items = []
        while True:
            page = self.clicks.query(**args)
            items += page["Items"]
            if "LastEvaluatedKey" not in page:
                return items
            args["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def get_storage():
    return DynamoStorage() if os.environ.get("LINKS_TABLE") else MemoryStorage()
