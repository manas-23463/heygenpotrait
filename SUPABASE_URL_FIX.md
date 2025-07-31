# Supabase URL Error Fix

## Problem Description

The application was encountering a 400 Bad Request error when trying to download audio files from Supabase URLs:

```
[COMBINED API ERROR] Process failed: Failed to download file: 400 Client Error: Bad Request for url: https://nlbqtmlsoftkftlyoada.supabase.co/storage/v1/object/sign/lisa/audio_acf64426a3ce467186%5B%E2%80%A6%5Dg2NzY5fQ.licqxFSUKW0Q9gKrVGHVPq4gn414fCOZhUjufj0g4y4
```

## Root Cause Analysis

1. **Expired Signed URLs**: Supabase signed URLs have time limits and expire after a certain period
2. **Authentication Issues**: Some Supabase URLs require specific authentication headers
3. **URL Format Problems**: The URL might be malformed or truncated
4. **File Not Found**: The file might not exist in the specified Supabase storage location

## Implemented Fixes

### 1. Enhanced Error Handling

The `download_audio_file()` function in `app.py` has been updated with:

- **Multiple retry attempts** with different headers for Supabase URLs
- **Detailed error logging** to help diagnose issues
- **Specific guidance** for Supabase URL problems
- **Fallback mechanisms** for different URL types

### 2. URL Validation Improvements

The `is_valid_audio_url()` function now:
- **Accepts Supabase URLs** even without direct file extensions
- **Provides better validation** for different URL formats
- **Handles both signed and public URLs**

### 3. Debugging Tools

Added `validate_supabase_url()` function that:
- **Analyzes URL format** and provides guidance
- **Identifies signed vs public URLs**
- **Warns about URL expiration**

### 4. Test Script

Created `test_supabase_url.py` to:
- **Test Supabase URLs** independently
- **Verify accessibility** before processing
- **Provide recommendations** for failed URLs

## Usage Recommendations

### For Supabase URLs:

1. **Check URL Validity**: Use the test script to verify URLs before processing
2. **Regenerate Expired URLs**: If URLs are expired, generate new signed URLs
3. **Use Public URLs**: Consider using public URLs instead of signed URLs when possible
4. **Verify File Existence**: Ensure files exist in Supabase storage

### For Better Compatibility:

1. **Use AWS S3 URLs**: The application is optimized for S3 storage
2. **Example S3 URL**: `https://your-bucket.s3.region.amazonaws.com/audio-file.mp3`
3. **Check CSV Files**: Ensure your CSV files contain valid S3 URLs

## Error Messages

The application now provides detailed error messages:

```
[ERROR] Supabase URL error detected. This might be due to:
[ERROR] 1. Expired signed URL (Supabase signed URLs have time limits)
[ERROR] 2. Missing authentication headers
[ERROR] 3. Incorrect URL format
[ERROR] 4. File not found in Supabase storage
[ERROR] Please check if the Supabase URL is still valid and accessible.
[SUGGESTION] Consider using AWS S3 URLs instead, as this application is optimized for S3 storage.
[SUGGESTION] Example S3 URL format: https://your-bucket.s3.region.amazonaws.com/audio-file.mp3
```

## Testing

Run the test script to verify Supabase URLs:

```bash
python3 test_supabase_url.py
```

## Next Steps

1. **Update CSV Files**: Replace expired Supabase URLs with valid S3 URLs
2. **Monitor Logs**: Check application logs for detailed error information
3. **Use S3 Storage**: Consider migrating to AWS S3 for better compatibility
4. **Regular URL Updates**: If using Supabase, implement regular URL regeneration

## Files Modified

- `app.py`: Enhanced download function and error handling
- `test_supabase_url.py`: New test script for URL validation
- `SUPABASE_URL_FIX.md`: This documentation file 