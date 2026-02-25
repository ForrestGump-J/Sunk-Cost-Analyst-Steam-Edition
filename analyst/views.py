from django.shortcuts import render
from django.conf import settings
import requests
from decouple import config

def home(request):
    context = {}

    if request.method == 'POST':
        error = None
        steam_id = request.POST.get('steam_id')
        api_key = config('STEAM_API_KEY')

        url = f"http://api.steampowered.com/IPlayerService/GetOwnedGames/v0001/?key={api_key}&steamid={steam_id}&format=json&include_appinfo=1"

        response = requests.get(url)
        data = response.json()

        if 'response' in data and 'games' in data['response']:
            all_games = data['response']['games']


            wasted_games = [g for g in all_games if g['playtime_forever'] < 60]
            wasted_games.sort(key=lambda x: x['playtime_forever'])
            bottom_games = wasted_games[:25]

            game_ids = [str(game['appid']) for game in bottom_games]
            ids_string = ','.join(game_ids)

            if ids_string:
                store_url = f"http://store.steampowered.com/api/appdetails?appids={ids_string}&filters=price_overview"
                store_response = requests.get(store_url)
                price_data = store_response.json()
            else:
                price_data = {}

            for game in bottom_games:
                appid = str(game['appid'])

                if price_data.get(appid, {}).get('success'):
                    game_data = price_data[appid]['data']

                    if isinstance(game_data, dict):
                        price_info = game_data.get('price_overview')
                    else:
                        price_info = None

                    if price_info:

                        price = price_info['final']/100
                        
                        game['price'] = price
                        game['currency'] = price_info['currency']
                    else:
                        game['price'] = 0
                else:
                    game['price'] = "Unknown"

                total_minutes = sum(game.get('playtime_forever',0) for game in bottom_games)
                total_hours = round(total_minutes / 60, 1)
            
            final_list = [g for g in bottom_games if g['price']>0]
            total_money_wasted = sum(g['price'] for g in final_list)

            context['games'] = final_list
            context['total_money_wasted'] = round(total_money_wasted, 2)
            context['steam_id'] = steam_id
        else:
            context[error] = "Could not find that user (or their profile is private)."
    return render(request, 'home.html', context)
