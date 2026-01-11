#!/usr/bin/env python3
# insta_phonegrab.py - Instagram Phone Extractor v2.0
import requests, json, re, sys, time, random
from urllib.parse import quote
import concurrent.futures

class InstaPhoneGrab:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'X-Requested-With': 'XMLHttpRequest'
        })
        self.proxies = self.get_proxies()
    
    def get_proxies(self):
        proxies = []
        try:
            resp = requests.get("https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all", timeout=10)
            proxies = [f"http://{line.strip()}" for line in resp.text.strip().split('\n')]
        except: pass
        return proxies
    
    def get_phone_from_profile(self, username):
        """Scrape phone from profile page"""
        try:
            url = f"https://www.instagram.com/{username}/?__a=1"
            resp = self.session.get(url, timeout=10)
            if resp.status_code != 200: return None
            
            data = resp.json()
            profile = data['graphql']['user']
            
            # Extract business phone
            phone = None
            if profile.get('business_phone_number'):
                phone = profile['business_phone_number']
            
            # Extract from bio
            bio = profile.get('biography', '')
            phone_match = re.findall(r'[\+]?[1-9][\d]{0,15}', bio)
            if phone_match: phone = phone_match[0]
            
            return {
                'username': username,
                'full_name': profile.get('full_name', ''),
                'phone': phone,
                'verified': profile.get('is_verified', False),
                'followers': profile.get('edge_followed_by', {}).get('count', 0)
            }
        except: return None
    
    def search_users(self, keyword, max_results=50):
        """Search users by keyword/username"""
        users = []
        search_url = f"https://www.instagram.com/web/search/topsearch/?query={quote(keyword)}"
        
        try:
            resp = self.session.get(search_url, timeout=15)
            data = resp.json()
            
            for user in data.get('users', [])[:max_results]:
                users.append({
                    'username': user['user']['username'],
                    'full_name': user['user']['full_name']
                })
        except: pass
        
        return users
    
    def mass_scrape(self, usernames):
        """Multi-thread phone extraction"""
        results = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(self.get_phone_from_profile, user['username']) for user in usernames]
            for future in concurrent.futures.as_completed(futures):
                result = future.result()
                if result and result['phone']:
                    results.append(result)
                    print(f"✅ \033[92m{result['username']}\033[0m → \033[91m{result['phone']}\033[0m")
        
        return results
    
    def banner(self):
        print('''\033[91m
  ██████╗██╗██████╗ ██████╗  ██████╗██╗  ██╗
  ██╔══██╗██║██╔══██╗██╔══██╗██╔═══██╗██║ ██╔╝
  ██║  ██║██║██████╔╝██║  ██║██║   ██║█████╔╝ 
  ██║  ██║██║██╔══██╗██║  ██║██║   ██║██╔═██╗ 
  ██████╔╝██║██║  ██║██████╔╝╚██████╔╝██║  ██╗
  ╚═════╝ ╚═╝╚═╝  ╚═╝╚═════╝  ╚═════╝ ╚═╝  ╚═╝\033[0m
\033[93m                       Phone Grabber v2.0\033[0m''')
    
    def save_results(self, results, filename):
        with open(filename, 'w') as f:
            for r in results:
                f.write(f"{r['username']},{r['full_name']},{r['phone']},{r['followers']}\n")
        print(f"\n💾 Saved {len(results)} phones → \033[92m{filename}\033[0m")
    
    def run(self):
        self.banner()
        print("\033[93m[1] Single Username\n[2] Mass Search\n[3] Phone List → CSV\033[0m")
        
        mode = input("\n⚡ Mode: ").strip()
        
        if mode == "1":
            username = input("\033[93m👤 Username: \033[0m").strip()
            result = self.get_phone_from_profile(username)
            if result and result['phone']:
                print(f"\n✅ \033[92m{result['username']}\033[0m → \033[91m{result['phone']}\033[0m")
                self.save_results([result], f"{username}_phones.txt")
            else:
                print("\033[91m❌ No phone found\033[0m")
        
        elif mode == "2":
            keyword = input("\033[93m🔍 Search keyword: \033[0m").strip()
            count = int(input("\033[93m📊 Max results [50]: \033[0m") or 50)
            
            print(f"\n🔎 Searching '{keyword}'...")
            users = self.search_users(keyword, count)
            print(f"Found {len(users)} users")
            
            results = self.mass_scrape(users)
            if results:
                self.save_results(results, f"{keyword}_phones.csv")
            else:
                print("\033[91m❌ No phones found\033[0m")
        
        elif mode == "3":
            usernames_file = input("\033[93m📄 Usernames file: \033[0m").strip()
            try:
                with open(usernames_file, 'r') as f:
                    usernames = [{'username': line.strip()} for line in f if line.strip()]
                results = self.mass_scrape(usernames)
                self.save_results(results, "phones_found.csv")
            except:
                print("\033[91m❌ File not found\033[0m")
        
        input("\n\033[92mPress Enter to continue...\033[0m")

if __name__ == "__main__":
    try:
        InstaPhoneGrab().run()
    except KeyboardInterrupt:
        print("\n\033[91mStopped\033[0m")

