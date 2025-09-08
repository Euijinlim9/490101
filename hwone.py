import requests
url = "https://student-info-api.netlify.app/.netlify/functions/submit_student_info"
data = {
    "UCID": "el296",
    "first_name": "euijin(jimmy)",
    "last_name": "lim",
    "github_username": "Euijinlim9",
    "discord_username": "soysauce#1876",
    "favorite_cartoon": "no favrorite cartoon",
    "favorite_language": "C",
    "movie_or_game_or_book": "caves of qud, or quasimorph",
    "section": "101"
}
response = requests.post(url, json=data)
print("Status:", response.status_code)
print("Body:", response.text)
