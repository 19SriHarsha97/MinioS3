import os
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv
from datetime import datetime
import json

def backup():
    load_dotenv()
    
    MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT')
    MINIO_ACCESS_KEY = os.getenv('MINIO_ACCESS_KEY')
    MINIO_SECRET_KEY = os.getenv('MINIO_SECRET_KEY')
    MINIO_BUCKET_NAME = os.getenv('MINIO_BUCKET_NAME')
    
    
    AWS_ACCESS_KEY_ID = os.getenv('AWS_ACCESS_KEY_ID')
    AWS_SECRET_ACCESS_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')
    AWS_S3_BUCKET_NAME = os.getenv('AWS_S3_BUCKET_NAME')
    AWS_REGION = os.getenv('AWS_REGION')
    
    try:
        minio_client = boto3.client(
            's3',
            endpoint_url = f'http://{MINIO_ENDPOINT}',
            aws_access_key_id=MINIO_ACCESS_KEY,
            aws_secret_access_key=MINIO_SECRET_KEY,
            config=boto3.session.Config(signature_version='s3v4')
        )
        
        print("Connected to MinIO")
        
        s3_client = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
        
        print("MinIO and S3 initialized")
        
    except Exception as e:
        print("Error in initializing", e)
        return

    
    try:
        
        minio_objects = minio_client.list_objects_v2(Bucket=MINIO_BUCKET_NAME).get('Contents', [])
        # print(minio_objects)
        m_keys = {obj['Key'] for obj in minio_objects}
        
        s3_objects = s3_client.list_objects_v2(Bucket=AWS_S3_BUCKET_NAME).get('Contents', [])
        s3_keys = {obj['Key'] for obj in s3_objects}
        # print(s3_objects)
    
        backup_files = list(m_keys - s3_keys)
        if "status.json" in backup_files:
            backup_files.remove("status.json")
        
        
        if not backup_files:
            print("No new files to backup")
        else:
            try:
                for key in backup_files:
                    print(f"Copying '{key} from MinIO to S3")
                    
                    response = minio_client.get_object(Bucket=MINIO_BUCKET_NAME, Key=key)
                    content = response['Body'].read()
                    print(key)
                    s3_client.put_object(
                        Bucket=AWS_S3_BUCKET_NAME,
                        Key=key,
                        Body=content
                    )
                    
                    print(f"Backed up : {key}")
            except Exception as ce:
                print("Error in backing up to S3: ", ce)
                
        status = {
            'status' : 'Successs',
            'timestamp' : datetime.now().isoformat(),
            'backed-up files': backup_files
            
        }
        
        minio_client.put_object(
            Bucket=MINIO_BUCKET_NAME,
            Key='status.json',
            Body=json.dumps(status, indent=4).encode('utf-8'),
            ContentType="application/json"
        )
        
    except ClientError as ce:
        print("Client Error : ", ce)
    except Exception as e:
        print("Error in backing up", e)
    
    
if __name__ == "__main__":
    print("Starting MinIO to S3 Backup")
    backup()
    print("Finished backing up")