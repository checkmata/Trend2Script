"""Single local Floci stack. No default AWS clients or external queue URLs."""
import io
import json
import time
import zipfile
from pathlib import Path

ENDPOINT = 'http://127.0.0.1:4576'
BUCKET = 'trend2script-local'
TABLE = 'Trend2Script'
FUNCTION = 't2s-score'
PARAM = '/t2s/youtube'
RULE = 't2s-collect'


class Cloud:
    def __init__(self):
        import boto3
        from botocore.config import Config
        session = boto3.Session(aws_access_key_id='test', aws_secret_access_key='test',
                                region_name='us-east-1')
        for name in ['s3','sqs','sns','ssm','events','lambda','dynamodb']:
            client = session.client(name,endpoint_url=ENDPOINT,
                config=Config(proxies={},retries={'max_attempts':1},read_timeout=90,
                              s3={'addressing_style':'path'}))
            setattr(self, 'fn' if name=='lambda' else name, client)
        self.urls = {}

    def setup(self):
        if BUCKET not in [b['Name'] for b in self.s3.list_buckets()['Buckets']]:
            self.s3.create_bucket(Bucket=BUCKET)
        if TABLE not in self.dynamodb.list_tables()['TableNames']:
            self.dynamodb.create_table(TableName=TABLE,BillingMode='PAY_PER_REQUEST',
                AttributeDefinitions=[dict(AttributeName='pk',AttributeType='S')],
                KeySchema=[dict(AttributeName='pk',KeyType='HASH')])
        try:
            self.source()
        except self.ssm.exceptions.ParameterNotFound:
            self.ssm.put_parameter(Name=PARAM,Value='MOCK',Type='String')
        topic = self.topic()
        for name in ['jobs','alerts']:
            url = self.sqs.create_queue(QueueName='t2s-'+name)['QueueUrl']
            arn = self.sqs.get_queue_attributes(QueueUrl=url,AttributeNames=['QueueArn'])['Attributes']['QueueArn']
            if name=='jobs':
                self.events.put_rule(Name=RULE,EventPattern=json.dumps({'source':['t2s.collect']}),State='ENABLED')
                r = self.events.put_targets(Rule=RULE,Targets=[dict(Id='jobs',Arn=arn)])
                if r['FailedEntryCount']:
                    raise RuntimeError(r)
            elif not any(s['Endpoint']==arn for s in self.sns.list_subscriptions_by_topic(TopicArn=topic)['Subscriptions']):
                self.sns.subscribe(TopicArn=topic,Protocol='sqs',Endpoint=arn)
        buf = io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            z.write(Path(__file__).with_name('score.py'),'score.py')
        try:
            self.fn.get_function(FunctionName=FUNCTION)
        except self.fn.exceptions.ResourceNotFoundException:
            self.fn.create_function(FunctionName=FUNCTION,Runtime='python3.12',Handler='score.handler',
                Role='arn:aws:iam::000000000000:role/t2s',Timeout=45,Code={'ZipFile':buf.getvalue()})
        else:
            self.fn.update_function_code(FunctionName=FUNCTION,ZipFile=buf.getvalue())

    def source(self):
        return self.ssm.get_parameter(Name=PARAM,WithDecryption=True)['Parameter']['Value']

    def topic(self):
        return self.sns.create_topic(Name='t2s-alerts')['TopicArn']

    def score(self,item,previous):
        r = self.fn.invoke(FunctionName=FUNCTION,Payload=json.dumps(dict(item=item,previous=previous)).encode())
        result = json.loads(r['Payload'].read())
        if 'FunctionError' in r or 'score' not in result:
            raise RuntimeError(result)
        return result

    def resources(self):
        return dict(S3=self.s3.head_bucket(Bucket=BUCKET)['ResponseMetadata']['HTTPStatusCode'],
            DynamoDB=self.dynamodb.describe_table(TableName=TABLE)['Table']['TableStatus'],
            Lambda=self.fn.get_function(FunctionName=FUNCTION)['Configuration']['Runtime'],
            EventBridge=self.events.describe_rule(Name=RULE)['State'],
            SSM='MOCK' if self.source()=='MOCK' else 'Configured',
            SNS=self.sns.list_subscriptions_by_topic(TopicArn=self.topic())['Subscriptions'][0]['Endpoint'],
            SQS=[self.url(n).split('/')[-1] for n in ['jobs','alerts']])

    def url(self,name):
        if name not in self.urls:
            self.urls[name]=self.sqs.get_queue_url(QueueName='t2s-'+name)['QueueUrl']
        return self.urls[name]

    def emit(self,data):
        r=self.events.put_events(Entries=[dict(Source='t2s.collect',DetailType='Snapshot',Detail=json.dumps(data))])
        if r['FailedEntryCount']:
            raise RuntimeError(r)

    def publish(self,data):
        self.sns.publish(TopicArn=self.topic(),Message=json.dumps(data))

    def consume(self,name,callback):
        url=self.url(name)
        for _ in range(20):
            batch=self.sqs.receive_message(QueueUrl=url,WaitTimeSeconds=1,VisibilityTimeout=180)
            if batch.get('Messages'):
                m=batch['Messages'][0]
                obj=json.loads(m['Body'])
                if 'Message' in obj:
                    obj=json.loads(obj['Message'])
                result=callback(obj.get('detail',obj))
                self.sqs.delete_message(QueueUrl=url,ReceiptHandle=m['ReceiptHandle'])
                return result
            time.sleep(.2)
        raise TimeoutError('No event in '+name+' queue. Check rule or subscription.')

    def save(self,key,data):
        self.s3.put_object(Bucket=BUCKET,Key=key,Body=json.dumps(data).encode(),ContentType='application/json')

    def load(self,key):
        return json.loads(self.s3.get_object(Bucket=BUCKET,Key=key)['Body'].read())

    def put(self,key,data,once=False):
        args={'ConditionExpression':'attribute_not_exists(pk)'} if once else {}
        try:
            self.dynamodb.put_item(TableName=TABLE,Item={'pk':{'S':key},'payload':{'S':json.dumps(data)}},**args)
            return True
        except self.dynamodb.exceptions.ConditionalCheckFailedException:
            return False

    def get(self,key):
        r=self.dynamodb.get_item(TableName=TABLE,Key={'pk':{'S':key}},ConsistentRead=True)
        return json.loads(r['Item']['payload']['S']) if 'Item' in r else None

    def rows(self):
        args={}
        while True:
            r=self.dynamodb.scan(TableName=TABLE,**args)
            for row in r['Items']:
                yield row['pk']['S'],json.loads(row['payload']['S'])
            if not r.get('LastEvaluatedKey'):
                break
            args['ExclusiveStartKey']=r['LastEvaluatedKey']

    def reset(self):
        for k,_ in list(self.rows()):
            if k.startswith(('video/demo-', 'alert/demo-', 'brief/demo-', 'log/demo-')):
                self.dynamodb.delete_item(TableName=TABLE,Key={'pk':{'S':k}})
        for page in self.s3.get_paginator('list_objects_v2').paginate(Bucket=BUCKET,Prefix='demo/'):
            for obj in page.get('Contents',[]):
                self.s3.delete_object(Bucket=BUCKET,Key=obj['Key'])
