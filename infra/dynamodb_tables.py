"""Helper script to provision CareWeave AI DynamoDB tables (AWS or DynamoDB Local)."""

import os
import boto3
from botocore.exceptions import ClientError

TABLE_DEFINITIONS = {
    "users": ("user_id", None),
    "health_profiles": ("user_id", None),
    "medical_records": ("user_id", "record_id"),
    "reminders": ("user_id", "reminder_id"),
    "doctors": ("doctor_id", None),
    "appointments": ("user_id", "appointment_id"),
    "emergency_requests": ("user_id", "request_id"),
    "emergency_contacts": ("user_id", "contact_id"),
    "healthcare_reports": ("report_id", None),
    "notifications": ("user_id", "notification_id"),
    "conversation_history": ("user_id", "message_id"),
    "audit_logs": ("user_id", "audit_id"),
}


def create_tables() -> None:
    region = os.getenv("AWS_REGION", "us-east-1")
    prefix = os.getenv("DYNAMODB_TABLE_PREFIX", "careweave_")
    endpoint = os.getenv("DYNAMODB_ENDPOINT_URL") or None

    client = boto3.client("dynamodb", region_name=region, endpoint_url=endpoint)

    for logical_name, (pk, sk) in TABLE_DEFINITIONS.items():
        table_name = f"{prefix}{logical_name}"
        attr_defs = [{"AttributeName": pk, "AttributeType": "S"}]
        key_schema = [{"AttributeName": pk, "KeyType": "HASH"}]
        if sk:
            attr_defs.append({"AttributeName": sk, "AttributeType": "S"})
            key_schema.append({"AttributeName": sk, "KeyType": "RANGE"})

        try:
            client.create_table(
                TableName=table_name,
                AttributeDefinitions=attr_defs,
                KeySchema=key_schema,
                BillingMode="PAY_PER_REQUEST",
            )
            print(f"Created table: {table_name}")
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ResourceInUseException":
                print(f"Table already exists: {table_name}")
            else:
                raise


if __name__ == "__main__":
    create_tables()
