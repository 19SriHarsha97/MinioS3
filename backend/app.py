import os
from dotenv import load_dotenv
import boto3
from botocore.exceptions import ClientError
from flask import Flask, request, jsonify
from werkzeug.utils import secure_filename
from flask_cors import CORS

load_dotenv()

app = Flask(__name__)

CORS(app)

MINIO_ENDPOINT = os.getenv('MINIO_ENDPOINT')
MINIO_ACCESS_KEY = os.getenv('MINIO_ACCESS_KEY')
MINIO_SECRET_KEY = os.getenv('MINIO_SECRET_KEY')
MINIO_BUCKET_NAME = os.getenv('MINIO_BUCKET_NAME')

try:
    minio_client = boto3.client(
        's3',
        endpoint_url = f'http://{MINIO_ENDPOINT}',
        aws_access_key_id=MINIO_ACCESS_KEY,
        aws_secret_access_key=MINIO_SECRET_KEY,
        config=boto3.session.Config(signature_version='s3v4')
    )
        
    print("Connected to MinIO")
    
except Exception as e:
    print("Error connecting to MINIO : ", e)
    minio_client = None
    

@app.route('/create', methods=['POST'])
def create_bucket():
    if not minio_client:
        return jsonify({"error" : "MinIO error"}), 500
    
    data = request.get_json()
    
    if not data or 'name' not in data:
        return jsonify({"error" : "Missing name field"}), 400
    
    name = data['name']
    
    try:
        minio_client.create_bucket(Bucket=name)
        print(f"Bucket created with name {name}")
        
        return jsonify({
            "message" : "Bucket created",
            "name" : name
        }), 201
        
    except ClientError as ce:
        print("Error in Bucket creation", e)
        return jsonify({"error" : "Bucket creation error"})
    except Exception as e:
        print("Server error")
        return jsonify({"error" : "Server error"})
    
    


@app.route('/upload', methods=['POST'])
def upload_file():
    print("upload called")
    if not minio_client:
        return jsonify({"error" : "MinIO error"}), 500
    
    if 'file' not in request.files:
        return jsonify({"error" : "No file uploaded"}), 400
    
    file= request.files['file']
    print(file.filename)
    if file.filename == '':
        return jsonify({'error' : "No file uploaded"}), 400

    if file:
        filename = secure_filename(file.filename)
        print(filename)
        try:
            minio_client.upload_fileobj(
                file,
                MINIO_BUCKET_NAME,
                filename
            )
            
            print("Successfully uploaded file to MinIO")
            
            return jsonify({
                "message" : "File uploaded successfully",
                "filename" : filename
            }), 201
            
        except ClientError as ce:
            print("Error while uploading to MinIO", ce)
            return jsonify({"error" : "Error during MinIO upload"}), 500
        except Exception as e:
            print("Server error")
            return jsonify({"error" : "Server error"}), 500
        
    return jsonify({"error" : "Invalid file"}), 400

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5001, debug=True)