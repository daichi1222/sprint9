import json
import boto3

def lambda_handler(event, context):
    try:
        # DynamoDBリソースの初期化
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table('InquiryTable')

        # Bedrockクライアントの初期化
        bedrock_agent = boto3.client("bedrock-agent-runtime")
        KNOWLEDGE_BASE_ID = "VKTDLNDOVQ"
        MODEL_ARN = "arn:aws:bedrock:us-east-1::foundation-model/anthropic.claude-3-sonnet-20240229-v1:0"

        # 入力パラメータのチェック
        if "id" not in event:
            return {
                'statusCode': 400,
                'body': json.dumps('id must be specified')
            }

        # DynamoDBから問い合わせ内容を取得
        id = event["id"]
        response = table.get_item(Key={"id": id})
        item = response.get("Item")

        if not"reviewText" in item:
            return {
                "statusCode": 404, 
                "body": "'reviewText' is missing."
            }

        reviewText = item["reviewText"]

        
        # 応答を生成
        response = bedrock_agent.retrieve_and_generate(
            input={"text": reviewText},
            retrieveAndGenerateConfiguration={
                "type": "KNOWLEDGE_BASE",
                "knowledgeBaseConfiguration": {
                    "knowledgeBaseId": KNOWLEDGE_BASE_ID,
                    "modelArn": MODEL_ARN
                }
            }
        )

        # 応答の取り出し
        generatedAnswer = response.get("output", {}).get("text", "").strip()

        # 回答をDynamoDBに保存
        table.update_item(
            Key={"id": id},
            UpdateExpression="SET answer = :ans",
            ExpressionAttributeValues={":ans": generatedAnswer}
        )

        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Answer generated and saved successfully.",
                "answer": generatedAnswer
            })
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps(f"Internal error: {str(e)}")
        }
