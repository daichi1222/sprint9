import json
import boto3

def lambda_handler(event, context):
    try:
        # DynamoDBリソースの初期化
        dynamodb = boto3.resource('dynamodb')
        table = dynamodb.Table('InquiryTable')

        # Bedrockクライアントを呼び出す
        bedrock = boto3.client("bedrock-runtime")
        MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0"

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

        if not "reviewText" in item:
            return {
                "statusCode": 404, 
                "body": "'reviewText' is missing."
            }

        reviewText = item["reviewText"]

        # Messages API用のプロンプトフォーマットを構築
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "以下の問い合わせ内容を読み、次のカテゴリの中から最も適切なものを1つだけ日本語で出力してください。\n"
                            "「質問」「改善要望」「ポジティブな感想」「ネガティブな感想」「その他」\n"
                            f"\n問い合わせ内容:\n{reviewText}"
                        )
                    }
                ]
            }
        ]

        # Messages API用のbodyを構築
        body = {
            "anthropic_version": "bedrock-2023-05-31", 
            "messages": messages,
            "max_tokens": 100,
            "temperature": 0.2,
            "stop_sequences": []
        }

        # invoke_modelを使い、bodyを更新
        bedrockResponse = bedrock.invoke_model(
            modelId=MODEL_ID,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body)
        )

        # レスポンスから回答を取り出す
        responseBody = json.loads(bedrockResponse["body"].read())
        category = responseBody["content"][0]["text"].strip()

        # 回答をDynamoDBに保存
        table.update_item(
            Key={"id": id},
            UpdateExpression="SET Category = :cat",
            ExpressionAttributeValues={":cat": category}
        )

        return {
            "statusCode": 200,
            "body": json.dumps({
                "message": "Category judged and saved successfully.",
                "category": category
            })
        }

    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps(f"Internal error: {str(e)}")
        }