import streamlit as st
import pandas as pd
from datetime import date
from nba_api.stats.static import players
from nba_api.stats.endpoints import playergamelog

# ============================================
# 🏀 Streamlit NBA Player Averages App
# ============================================

st.title("🏀 NBA Player Averages Viewer")

# ---------------------------
# Helper function: detect current NBA season
# ---------------------------
def current_season_string():
    today = date.today()
    year = today.year
    # NBA season typically starts in October and ends around June
    if today.month >= 10:
        start_year = year
        end_year = (year + 1) % 100
    else:
        start_year = year - 1
        end_year = year % 100
    return f"{start_year}-{end_year:02d}"

# ---------------------------
# Helper function: get player game log
# ---------------------------
@st.cache_data
def get_player_gamelog(player_name: str, season: str):
    player_info = players.find_players_by_full_name(player_name)
    if not player_info:
        return None, None

    player_id = player_info[0]['id']

    try:
        gamelog = playergamelog.PlayerGameLog(player_id=player_id, season=season)
        df = gamelog.get_data_frames()[0]

        # If no games yet this season, fallback to previous one
        if df.empty:
            start_year = int(season.split("-")[0]) - 1
            end_year = (start_year + 1) % 100
            fallback_season = f"{start_year}-{end_year:02d}"
            gamelog = playergamelog.PlayerGameLog(player_id=player_id, season=fallback_season)
            df = gamelog.get_data_frames()[0]
            season = fallback_season

        # Clean and sort
        df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])
        df = df.sort_values('GAME_DATE', ascending=False)
        return df, season

    except Exception as e:
        st.error(f"Error fetching game log: {e}")
        return None, None

# ---------------------------
# User inputs
# ---------------------------
player_name = st.text_input("Enter player name:", "Luka Doncic")
num_games = st.number_input("Number of recent games to average:", 1, 20, 5)

if st.button("Get Averages"):
    season = current_season_string()
    df, season_used = get_player_gamelog(player_name, season)

    if df is None or df.empty:
        st.error("No game data found for that player.")
    else:
        st.success(f"Showing results for {player_name} — Season {season_used}")
        recent = df.head(num_games)

        # Calculate averages
        stats_cols = ['MIN', 'PTS', 'REB', 'AST', 'STL', 'BLK', 'TOV', 'FG_PCT', 'FG3_PCT', 'FT_PCT']
        available_stats = [c for c in stats_cols if c in recent.columns]
        averages = recent[available_stats].mean().round(2)

        # Show table
        st.subheader(f"Last {num_games} Games")
        st.dataframe(recent[['GAME_DATE', 'MATCHUP'] + available_stats])

        # Show averages
        st.subheader("Averages")
        for stat, value in averages.items():
            st.write(f"**{stat}:** {value}")

        # Optional: plot points over recent games
        st.line_chart(recent.set_index('GAME_DATE')['PTS'])
