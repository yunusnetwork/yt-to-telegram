import os
import requests
from keep_alive import keep_alive
from yt_dlp import YoutubeDL
from yt_dlp.utils import sanitize_filename

# Set your credentials here
YOUTUBE_API_KEY = 'AIzaSyDpcF8R8r_Z5WRepXhP9IWP8Kx6I9-8urY'
PLAYLIST_ID = 'PLcYOI6dtU0Su_4e1ACWmW23gXkfOo_GMv'
TELEGRAM_TOKEN = '8363370769:AAGOlqqFY07ohn1bN-EwS8tmfloSKOL1yAU'
CHAT_ID = '-4838671383'
DOWNLOADED_FILE = 'downloaded.txt'

def fetch_playlist_videos():
    base_url = 'https://www.googleapis.com/youtube/v3/playlistItems'
    video_ids = []
    next_page_token = ''
    
    while True:
        params = {
            'part': 'snippet',
            'maxResults': 50,
            'playlistId': PLAYLIST_ID,
            'key': YOUTUBE_API_KEY,
            'pageToken': next_page_token
        }

        try:
            response = requests.get(base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            for item in data['items']:
                video_id = item['snippet']['resourceId']['videoId']
                video_ids.append(video_id)

            # Check if there's another page
            next_page_token = data.get('nextPageToken')
            if not next_page_token:
                break

        except requests.exceptions.RequestException as e:
            print(f"Error fetching playlist: {e}")
            break

    return video_ids



def download_mp3(video_id):
    url = f'https://www.youtube.com/watch?v={video_id}'

    try:
        with YoutubeDL({'quiet': True}) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as e:
        print(f"⚠️ Skipping {video_id}: {e}")
        return None

    title = sanitize_filename(info['title'], restricted=True)
    filename = f"{title}.mp3"

    # ✅ Correct usage of full path
    cookies_path = os.path.join(os.path.dirname(__file__), "cookies.txt")

    ydl_opts = {
        'format': 'bestaudio/best',
        'outtmpl': f"{title}.%(ext)s",
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
        }],
        'cookiefile': cookies_path,  # ✅ use the full path
        'quiet': True
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except Exception as e:
        print(f"⚠️ Download failed for {video_id}: {e}")
        return None

    if not os.path.exists(filename):
        print(f"⚠️ File not found after download: {filename}")
        return None
    
    return filename


def send_to_telegram(file_path):
    url = f'https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendAudio'
    with open(file_path, 'rb') as f:
        response = requests.post(url, data={'chat_id': CHAT_ID}, files={'audio': f})

    if response.status_code == 200:
        print(f"✅ Sent {file_path} to Telegram")
    else:
        print(f"❌ Failed to send {file_path}: {response.text}")

def main():
    if not os.path.exists(DOWNLOADED_FILE):
        open(DOWNLOADED_FILE, 'w').close()

    with open(DOWNLOADED_FILE, 'r') as f:
        downloaded = f.read().splitlines()

    video_ids = fetch_playlist_videos()
    new_videos = [vid for vid in video_ids if vid not in downloaded]

    for vid in new_videos:
        try:
            mp3 = download_mp3(vid)
            if mp3 is None:
                with open("failed.txt", "a") as fail_log:
                    fail_log.write(f"{vid}\n")
                continue
            send_to_telegram(mp3)
            os.remove(mp3)
            with open(DOWNLOADED_FILE, 'a') as f:
                f.write(f'{vid}\n')
        except Exception as e:
            print(f"Error with {vid}: {e}")


import time

if __name__ == "__main__":
    keep_alive()
    while True:
        main()
        print("✅ Finished checking playlist, waiting 10 seconds...")
        time.sleep(10)  # wait 300 seconds (5 minutes) before checking again
       
