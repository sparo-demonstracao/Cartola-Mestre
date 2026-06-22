import os
import json
from dotenv import load_dotenv
from googleapiclient.discovery import build

# Load environment variables
load_dotenv()

YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")

def get_latest_videos(channels_file="canais_alvo.json"):
    if not YOUTUBE_API_KEY:
        raise ValueError("YOUTUBE_API_KEY not found in environment variables.")

    youtube = build("youtube", "v3", developerKey=YOUTUBE_API_KEY)
    
    with open(channels_file, "r", encoding="utf-8") as f:
        config = json.load(f)
        
    canais = config.get("canais", [])
    videos_recentes = []
    
    for channel_id in canais:
        try:
            # Query the search endpoint for the latest video of the channel
            request = youtube.search().list(
                part="snippet",
                channelId=channel_id,
                maxResults=1,
                order="date",
                type="video"
            )
            response = request.execute()
            
            if response.get("items"):
                item = response["items"][0]
                video_id = item["id"]["videoId"]
                snippet = item["snippet"]
                
                videos_recentes.append({
                    "canal": snippet["channelTitle"],
                    "url": f"https://youtube.com/watch?v={video_id}",
                    "titulo_video": snippet["title"]
                })
        except Exception as e:
            print(f"Error fetching video for channel {channel_id}: {e}")
            
    output = {
        "videos_recentes": videos_recentes
    }
    
    return output

if __name__ == "__main__":
    result = get_latest_videos()
    print(json.dumps(result, indent=2, ensure_ascii=False))
