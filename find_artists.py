import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
import time
import requests
import re

def find_similar_artists(artist_url, client_id, client_secret, max_popularity=10):
    sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=client_id, client_secret=client_secret))
    artist_id = artist_url.split('/')[-1].split('?')[0]
    related = sp.artist_related_artists(artist_id)
    top_tracks = sp.artist_top_tracks(artist_id)
    recommended_artists = set()
    if top_tracks['tracks']:
        seed_tracks = [track['id'] for track in top_tracks['tracks'][:3]]
        recommendations = sp.recommendations(seed_tracks=seed_tracks, limit=50)
        for track in recommendations['tracks']:
            for artist in track['artists']:
                recommended_artists.add((artist['id'], artist['name'], artist['popularity']))
    all_artists = {}
    for artist in related['artists']:
        if artist['popularity'] <= max_popularity:
            all_artists[artist['id']] = {
                'name': artist['name'],
                'popularity': artist['popularity'],
                'spotify_id': artist['id'],
                'genres': artist.get('genres', [])
            }
    for artist_id, name, popularity in recommended_artists:
        if popularity <= max_popularity and artist_id not in all_artists:
            all_artists[artist_id] = {
                'name': name,
                'popularity': popularity,
                'spotify_id': artist_id,
                'genres': []
            }
    def find_instagram(artist_name, artist_id):
        try:
            artist_data = sp.artist(artist_id)
            if artist_data.get('external_urls'):
                for url in artist_data['external_urls'].values():
                    if 'instagram.com' in url:
                        return url
            probable_username = re.sub(r'[^a-zA-Z0-9_]', '', artist_name.lower().replace(' ', '_'))
            return None
        except:
            return None
    results = []
    for artist_id, data in all_artists.items():
        ig_link = find_instagram(data['name'], artist_id)
        results.append({
            'name': data['name'],
            'spotify_url': f"https://open.spotify.com/artist/{artist_id}",
            'popularity': data['popularity'],
            'instagram_url': ig_link,
            'genres': data['genres']
        })
    return results

def get_artist_by_url(url, client_id, client_secret):
    sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(client_id=client_id, client_secret=client_secret))
    artist_id = url.split('/')[-1].split('?')[0]
    artist = sp.artist(artist_id)
    return {
        'name': artist['name'],
        'popularity': artist['popularity'],
        'followers': artist['followers']['total'],
        'genres': artist.get('genres', [])
    }
