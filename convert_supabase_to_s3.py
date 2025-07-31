#!/usr/bin/env python3

import csv
import os
import re
from urllib.parse import urlparse

def convert_supabase_to_s3_url(supabase_url, s3_bucket, s3_region):
    """
    Convert a Supabase URL to an S3 URL format
    
    Args:
        supabase_url: The Supabase URL to convert
        s3_bucket: The S3 bucket name
        s3_region: The S3 region (e.g., 'ap-south-1')
    
    Returns:
        S3 URL or None if conversion fails
    """
    try:
        # Parse the Supabase URL
        parsed = urlparse(supabase_url)
        
        # Extract the file path from Supabase URL
        # Supabase URLs typically have format: /storage/v1/object/sign/bucket/path/to/file
        path_parts = parsed.path.split('/')
        
        # Find the file path after the bucket name
        if 'storage' in path_parts and 'object' in path_parts:
            # Find the index after 'object'
            object_index = path_parts.index('object')
            if len(path_parts) > object_index + 2:
                # Skip 'sign' and 'bucket' parts, get the file path
                file_path = '/'.join(path_parts[object_index + 3:])
                
                # Construct S3 URL
                s3_url = f"https://{s3_bucket}.s3.{s3_region}.amazonaws.com/{file_path}"
                return s3_url
        
        return None
    except Exception as e:
        print(f"Error converting URL {supabase_url}: {e}")
        return None

def process_csv_file(input_csv, output_csv, s3_bucket, s3_region):
    """
    Process a CSV file and convert Supabase URLs to S3 URLs
    
    Args:
        input_csv: Path to input CSV file
        output_csv: Path to output CSV file
        s3_bucket: S3 bucket name
        s3_region: S3 region
    """
    try:
        # Read the input CSV
        rows = []
        with open(input_csv, 'r', encoding='utf-8') as file:
            reader = csv.reader(file)
            rows = list(reader)
        
        # Process each row
        converted_count = 0
        for i, row in enumerate(rows):
            if i == 0:  # Skip header row
                continue
            
            if len(row) >= 3:  # Ensure we have enough columns
                audio_url = row[2].strip()
                
                # Check if it's a Supabase URL
                if 'supabase.co' in audio_url:
                    print(f"Processing row {i+1}: {audio_url}")
                    
                    # Convert to S3 URL
                    s3_url = convert_supabase_to_s3_url(audio_url, s3_bucket, s3_region)
                    
                    if s3_url:
                        row[2] = s3_url
                        converted_count += 1
                        print(f"  Converted to: {s3_url}")
                    else:
                        print(f"  Failed to convert URL")
        
        # Write the output CSV
        with open(output_csv, 'w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerows(rows)
        
        print(f"\nConversion completed!")
        print(f"Input file: {input_csv}")
        print(f"Output file: {output_csv}")
        print(f"URLs converted: {converted_count}")
        
    except Exception as e:
        print(f"Error processing CSV file: {e}")

def main():
    """Main function to run the conversion utility"""
    print("Supabase to S3 URL Converter")
    print("=" * 40)
    
    # Configuration - update these values
    s3_bucket = "lisa-research"  # Your S3 bucket name
    s3_region = "ap-south-1"     # Your S3 region
    
    # Find CSV files in bulk_csv folder
    csv_folder = "bulk_csv"
    if not os.path.exists(csv_folder):
        print(f"❌ CSV folder not found: {csv_folder}")
        return
    
    csv_files = [f for f in os.listdir(csv_folder) if f.endswith('.csv')]
    
    if not csv_files:
        print(f"❌ No CSV files found in {csv_folder}")
        return
    
    print(f"📁 Found CSV files: {csv_files}")
    print(f"🔧 Using S3 bucket: {s3_bucket}")
    print(f"🌍 Using S3 region: {s3_region}")
    print()
    
    for csv_file in csv_files:
        input_path = os.path.join(csv_folder, csv_file)
        output_path = os.path.join(csv_folder, f"converted_{csv_file}")
        
        print(f"🔄 Processing: {csv_file}")
        process_csv_file(input_path, output_path, s3_bucket, s3_region)
        print()

if __name__ == "__main__":
    main() 