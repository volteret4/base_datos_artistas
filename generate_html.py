
#!/usr/bin/env python3
"""
Generador de páginas web para la biblioteca musical.
Uso: python3 generar_web.py ruta/a/musica_local.sqlite [carpeta_salida]
"""
import sqlite3
import sys
import os
import json
import re
from pathlib import Path
from html import escape

def slugify(name):
    name = name.lower()
    name = re.sub(r'\s+', '_', name)
    name = re.sub(r'[^a-z0-9_]', '', name)
    return name

def artist_filename(artist_id, name):
    return f"artista_{artist_id}_{slugify(name)}.html"

def safe(val, default=''):
    if val is None: return default
    return str(val).strip()

def parse_json_field(val):
    if not val: return []
    try: return json.loads(val)
    except: return []

def format_duration(seconds):
    if not seconds: return ''
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h: return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"

CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;0,900;1,400&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #0a0a08;
    --surface: #111110;
    --surface2: #1a1a17;
    --gold: #c9a84c;
    --gold-dim: #7a6230;
    --cream: #f0e8d5;
    --cream-dim: #8a8070;
    --red: #c94c4c;
    --text: #e8e0cc;
    --border: #2a2a25;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'DM Mono', monospace;
    min-height: 100vh;
  }
  body::before {
    content: '';
    position: fixed;
    inset: 0;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.04'/%3E%3C/svg%3E");
    pointer-events: none;
    z-index: 9999;
    opacity: 0.4;
  }
  a { color: inherit; text-decoration: none; }
  /* NAV */
  .nav {
    padding: 20px 40px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 20px;
  }
  .back-btn {
    font-size: 11px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--gold);
    border: 1px solid var(--gold-dim);
    padding: 8px 16px;
    transition: all 0.2s;
  }
  .back-btn:hover { background: rgba(201,168,76,0.1); }
  .nav-breadcrumb { color: var(--cream-dim); font-size: 12px; }

  /* HERO */
  .hero {
    display: grid;
    grid-template-columns: 280px 1fr;
    gap: 0;
    border-bottom: 1px solid var(--border);
    min-height: 320px;
  }
  @media (max-width: 700px) { .hero { grid-template-columns: 1fr; } }
  .hero-art {
    background: var(--surface);
    position: relative;
    overflow: hidden;
    min-height: 280px;
  }
  .hero-art img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    opacity: 0.85;
  }
  .hero-art-placeholder {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'Playfair Display', serif;
    font-size: 5rem;
    color: var(--gold-dim);
    font-style: italic;
    min-height: 280px;
  }
  .hero-info {
    padding: 40px 50px;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }
  .artist-label {
    font-size: 10px;
    letter-spacing: 4px;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 12px;
  }
  .artist-name {
    font-family: 'Playfair Display', serif;
    font-size: clamp(2.5rem, 5vw, 4.5rem);
    font-weight: 900;
    color: var(--cream);
    line-height: 1;
    letter-spacing: -1px;
    margin-bottom: 20px;
  }
  .artist-meta-row {
    display: flex;
    flex-wrap: wrap;
    gap: 20px;
    margin-bottom: 20px;
  }
  .meta-chip {
    font-size: 11px;
    letter-spacing: 1px;
    color: var(--cream-dim);
  }
  .meta-chip strong { color: var(--cream); }
  .tags-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 20px; }
  .tag {
    padding: 3px 10px;
    background: rgba(201,168,76,0.1);
    border: 1px solid var(--gold-dim);
    font-size: 10px;
    color: var(--gold);
    letter-spacing: 1px;
  }
  .links-row { display: flex; flex-wrap: wrap; gap: 8px; }
  .ext-link {
    padding: 6px 14px;
    border: 1px solid var(--border);
    font-size: 10px;
    letter-spacing: 1px;
    text-transform: uppercase;
    color: var(--cream-dim);
    transition: all 0.2s;
  }
  .ext-link:hover { border-color: var(--gold); color: var(--gold); }

  /* CONTENT LAYOUT */
  .content {
    max-width: 1200px;
    margin: 0 auto;
    padding: 60px 40px;
    display: grid;
    grid-template-columns: 1fr 340px;
    gap: 60px;
    align-items: start;
  }
  @media (max-width: 900px) { .content { grid-template-columns: 1fr; } }

  /* SECTION */
  .section { margin-bottom: 50px; }
  .section-title {
    font-size: 10px;
    letter-spacing: 4px;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 20px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
    position: relative;
  }
  .section-title::after {
    content: '';
    position: absolute;
    bottom: -1px;
    left: 0;
    width: 40px;
    height: 1px;
    background: var(--gold);
  }

  /* BIO */
  .bio-text {
    font-size: 14px;
    line-height: 1.8;
    color: var(--cream-dim);
    max-width: 680px;
  }
  .bio-text p { margin-bottom: 1em; }

  /* ALBUMS */
  .album-list { display: flex; flex-direction: column; gap: 0; }
  .album-item {
    display: grid;
    grid-template-columns: 60px 1fr auto;
    gap: 16px;
    align-items: center;
    padding: 16px 0;
    border-bottom: 1px solid var(--border);
  }
  .album-year {
    font-family: 'Playfair Display', serif;
    font-size: 1.2rem;
    color: var(--gold-dim);
    font-weight: 700;
    text-align: right;
  }
  .album-name {
    font-family: 'Playfair Display', serif;
    font-size: 1rem;
    color: var(--cream);
    font-weight: 700;
    margin-bottom: 3px;
  }
  .album-sub { font-size: 11px; color: var(--cream-dim); letter-spacing: 0.5px; }
  .album-tracks { font-size: 11px; color: var(--gold-dim); white-space: nowrap; }

  /* SONGS TABLE */
  .songs-album-group { margin-bottom: 30px; }
  .songs-album-name {
    font-family: 'Playfair Display', serif;
    font-size: 0.95rem;
    color: var(--gold);
    font-style: italic;
    margin-bottom: 10px;
    padding-left: 8px;
    border-left: 2px solid var(--gold);
  }
  .song-row {
    display: grid;
    grid-template-columns: 30px 1fr 60px;
    gap: 10px;
    align-items: center;
    padding: 8px 0;
    border-bottom: 1px solid rgba(42,42,37,0.5);
    font-size: 12px;
  }
  .song-row:hover { background: rgba(201,168,76,0.03); }
  .song-num { color: var(--gold-dim); text-align: right; font-size: 11px; }
  .song-title { color: var(--cream-dim); }
  .song-duration { color: var(--cream-dim); text-align: right; font-size: 11px; }

  /* SIDEBAR */
  .sidebar-card {
    background: var(--surface);
    border: 1px solid var(--border);
    padding: 24px;
    margin-bottom: 20px;
  }
  .sidebar-card-title {
    font-size: 9px;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 16px;
  }
  .info-row {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    padding: 8px 0;
    border-bottom: 1px solid var(--border);
    font-size: 12px;
    gap: 10px;
  }
  .info-row:last-child { border-bottom: none; }
  .info-key { color: var(--cream-dim); flex-shrink: 0; }
  .info-val { color: var(--cream); text-align: right; word-break: break-all; }
  .score-display {
    text-align: center;
    padding: 10px 0;
  }
  .score-big {
    font-family: 'Playfair Display', serif;
    font-size: 3.5rem;
    font-weight: 900;
    color: var(--gold);
    line-height: 1;
  }
  .score-label { font-size: 10px; color: var(--cream-dim); letter-spacing: 2px; margin-top: 4px; }

  /* SIMILAR */
  .similar-list { display: flex; flex-direction: column; gap: 8px; }
  .similar-item {
    padding: 10px 14px;
    background: var(--surface2);
    font-size: 12px;
    color: var(--cream-dim);
    border-left: 2px solid var(--border);
    transition: all 0.2s;
    cursor: pointer;
  }
  .similar-item:hover { border-color: var(--gold); color: var(--cream); }

  /* CHARTS */
  .chart-entry {
    padding: 10px 0;
    border-bottom: 1px solid var(--border);
    font-size: 12px;
  }
  .chart-pos {
    font-family: 'Playfair Display', serif;
    font-size: 1.4rem;
    color: var(--gold);
    font-weight: 700;
  }
  .chart-name { color: var(--cream-dim); font-size: 11px; }

  /* CONCERTS */
  .concert-item {
    padding: 12px 0;
    border-bottom: 1px solid var(--border);
    font-size: 12px;
  }
  .concert-date { color: var(--gold); font-size: 11px; letter-spacing: 1px; }
  .concert-venue { color: var(--cream); margin: 3px 0; }
  .concert-city { color: var(--cream-dim); font-size: 11px; }

  /* SCROBBLES */
  .scrobble-num {
    font-family: 'Playfair Display', serif;
    font-size: 2.5rem;
    font-weight: 900;
    color: var(--gold);
    line-height: 1;
  }
  .scrobble-label { font-size: 10px; color: var(--cream-dim); letter-spacing: 2px; }
</style>
"""

def generate_artist_page(conn, artist, output_dir):
    c = conn.cursor()
    artist_id = artist['id']
    name = safe(artist['name'], 'Artista')

    # Albums
    c.execute("""
        SELECT al.*, 
               am.metascore, am.num_critics, am.metacritic_url,
               aa.critic_score, aa.user_score, aa.aoty_url
        FROM albums al
        LEFT JOIN album_metacritic am ON am.album_id = al.id
        LEFT JOIN album_aoty aa ON aa.album_id = al.id
        WHERE al.artist_id = ?
        ORDER BY al.year ASC NULLS LAST
    """, (artist_id,))
    cols = [d[0] for d in c.description]
    albums = [dict(zip(cols, row)) for row in c.fetchall()]

    # Songs grouped by album
    c.execute("""
        SELECT s.*, sl.spotify_url as song_spotify, sl.youtube_url as song_youtube
        FROM songs s
        LEFT JOIN song_links sl ON sl.song_id = s.id
        WHERE s.album_artist = ? OR s.artist = ?
        ORDER BY s.album, s.track_number, s.title
    """, (name, name))
    cols = [d[0] for d in c.description]
    songs = [dict(zip(cols, row)) for row in c.fetchall()]

    # Group songs by album
    songs_by_album = {}
    for s in songs:
        alb = safe(s.get('album'), '—')
        songs_by_album.setdefault(alb, []).append(s)

    # Similar artists
    similar_raw = safe(artist.get('similar_artists'))
    similar = [s.strip() for s in similar_raw.split(',') if s.strip()][:8] if similar_raw else []

    # Networks (social links)
    c.execute("SELECT * FROM artists_networks WHERE artist_id = ?", (artist_id,))
    r = c.fetchone()
    networks = {}
    if r:
        cols_n = [d[0] for d in c.description]
        networks = dict(zip(cols_n, r))

    # Setlist concerts
    c.execute("""
        SELECT eventDate, venue_name, city_name, country_name, tour
        FROM artists_setlistfm
        WHERE artist_id = ?
        ORDER BY eventDate DESC
        LIMIT 10
    """, (artist_id,))
    concerts = [{'date': r[0], 'venue': r[1], 'city': r[2], 'country': r[3], 'tour': r[4]}
                for r in c.fetchall()]

    # Scrobble count
    c.execute("SELECT COUNT(*) FROM scrobbles WHERE artist_id = ?", (artist_id,))
    scrobbles = c.fetchone()[0] or 0

    # RYM data
    c.execute("SELECT * FROM rym_artists WHERE artist_id = ?", (artist_id,))
    r = c.fetchone()
    rym = {}
    if r:
        cols_r = [d[0] for d in c.description]
        rym = dict(zip(cols_r, r))

    # Discogs info
    c.execute("SELECT * FROM artists_discogs_info WHERE artist_id = ?", (artist_id,))
    r = c.fetchone()
    discogs_info = {}
    if r:
        cols_d = [d[0] for d in c.description]
        discogs_info = dict(zip(cols_d, r))

    # Billboard charts appearances
    c.execute("""
        SELECT 'Billboard Hot 100' as chart, título as title, año, posición_pico as pos
        FROM billboard_hot100_topten WHERE artist_id = ?
        UNION ALL
        SELECT 'Billboard Year-End', título, año, posición
        FROM billboard_yearend_singles WHERE artist_id = ?
        ORDER BY año DESC LIMIT 10
    """, (artist_id, artist_id))
    charts = [{'chart': r[0], 'title': r[1], 'year': r[2], 'pos': r[3]} for r in c.fetchall()]

    # Build HTML
    title_esc = escape(name)
    filename = artist_filename(artist_id, name)

    # Bio text
    bio = safe(artist.get('bio')) or safe(rym.get('biography')) or safe(discogs_info.get('profile')) or ''
    if bio and len(bio) > 3000:
        bio = bio[:3000] + '…'
    bio_html = ''.join(f'<p>{escape(p.strip())}</p>' for p in bio.split('\n') if p.strip()) if bio else '<p>Sin biografía disponible.</p>'

    # External links
    ext_links = []
    link_map = [
        ('spotify_url', 'Spotify'), ('youtube_url', 'YouTube'), ('lastfm_url', 'Last.fm'),
        ('musicbrainz_url', 'MusicBrainz'), ('discogs_url', 'Discogs'),
        ('bandcamp_url', 'Bandcamp'), ('wikipedia_url', 'Wikipedia'), ('website', 'Web')
    ]
    for field, label in link_map:
        url = safe(artist.get(field)) or safe(networks.get(field.replace('_url','').replace('musicbrainz','musicbrainz').replace('rateyourmusic','rateyourmusic')))
        if not url and label == 'Spotify': url = safe(networks.get('spotify'))
        if not url and label == 'Last.fm': url = safe(networks.get('lastfm'))
        if not url and label == 'Wikipedia': url = safe(networks.get('wikipedia'))
        if not url and label == 'YouTube': url = safe(networks.get('youtube'))
        if not url and label == 'Bandcamp': url = safe(networks.get('bandcamp'))
        if url:
            ext_links.append(f'<a class="ext-link" href="{escape(url)}" target="_blank">{label}</a>')

    # Tags
    tags_raw = safe(artist.get('tags'))
    tags_html = ''
    if tags_raw:
        tags = [t.strip() for t in tags_raw.split(',') if t.strip()][:10]
        tags_html = '<div class="tags-row">' + ''.join(f'<span class="tag">{escape(t)}</span>' for t in tags) + '</div>'

    # Meta row
    meta_parts = []
    if artist.get('origin') or artist.get('origen'):
        meta_parts.append(f'<span class="meta-chip"><strong>{escape(safe(artist.get("origin") or artist.get("origen")))}</strong></span>')
    if artist.get('formed_year'):
        meta_parts.append(f'<span class="meta-chip">Formado en <strong>{artist["formed_year"]}</strong></span>')
    if len(albums):
        meta_parts.append(f'<span class="meta-chip"><strong>{len(albums)}</strong> álbumes</span>')
    if len(songs):
        meta_parts.append(f'<span class="meta-chip"><strong>{len(songs)}</strong> canciones</span>')
    meta_html = '<div class="artist-meta-row">' + ''.join(meta_parts) + '</div>' if meta_parts else ''

    # Albums HTML
    albums_html = '<div class="album-list">'
    for alb in albums:
        sub_parts = []
        if alb.get('genre'): sub_parts.append(escape(safe(alb['genre'])))
        if alb.get('label'): sub_parts.append(escape(safe(alb['label'])))
        if alb.get('total_tracks'): sub_parts.append(f"{alb['total_tracks']} canciones")
        metascore = alb.get('metascore')
        ms_html = f'<span style="color:var(--gold);font-family:Playfair Display,serif;font-weight:700">{metascore}</span>' if metascore else ''
        albums_html += f"""<div class="album-item">
          <div class="album-year">{escape(safe(alb.get('year') or alb.get('originalyear'), '?'))}</div>
          <div>
            <div class="album-name">{escape(safe(alb.get('name'),'—'))}</div>
            <div class="album-sub">{' · '.join(sub_parts)}</div>
          </div>
          <div class="album-tracks">{ms_html}</div>
        </div>"""
    albums_html += '</div>'

    # Songs HTML
    songs_html = ''
    for alb_name, alb_songs in songs_by_album.items():
        songs_html += f'<div class="songs-album-group"><div class="songs-album-name">{escape(alb_name)}</div>'
        for s in alb_songs:
            dur = format_duration(s.get('duration'))
            num = s.get('track_number') or ''
            songs_html += f"""<div class="song-row">
              <span class="song-num">{num}</span>
              <span class="song-title">{escape(safe(s.get('title'),'—'))}</span>
              <span class="song-duration">{dur}</span>
            </div>"""
        songs_html += '</div>'

    # Sidebar: info card
    info_rows = []
    def info_row(key, val):
        if val: info_rows.append(f'<div class="info-row"><span class="info-key">{key}</span><span class="info-val">{escape(str(val))}</span></div>')

    info_row('Origen', safe(artist.get('origin') or artist.get('origen')))
    info_row('Año formación', safe(artist.get('formed_year')))
    info_row('Alias', safe(artist.get('aliases')))
    info_row('Miembro de', safe(artist.get('member_of')))
    if rym.get('birth_date'): info_row('Nacimiento', safe(rym['birth_date']))
    if rym.get('birth_place'): info_row('Lugar', safe(rym['birth_place']))
    if discogs_info.get('realname'): info_row('Nombre real', safe(discogs_info['realname']))
    if discogs_info.get('groups'): info_row('Grupos', safe(discogs_info['groups'])[:100])
    info_row('Scrobbles', f'{scrobbles:,}' if scrobbles else '')

    info_card = ''
    if info_rows:
        info_card = f'<div class="sidebar-card"><div class="sidebar-card-title">Información</div>{"".join(info_rows)}</div>'

    # Sidebar: scores
    scores_html = ''
    # RYM score
    if rym.get('avg_rating'):
        scores_html += f'''<div class="sidebar-card">
          <div class="sidebar-card-title">RateYourMusic</div>
          <div class="score-display">
            <div class="score-big">{rym["avg_rating"]:.2f}</div>
            <div class="score-label">{rym.get("rating_count",0):,} valoraciones</div>
          </div>
        </div>'''

    # Similar artists
    similar_html = ''
    if similar:
        items = ''.join(f'<div class="similar-item">{escape(s)}</div>' for s in similar)
        similar_html = f'<div class="sidebar-card"><div class="sidebar-card-title">Artistas similares</div><div class="similar-list">{items}</div></div>'

    # Concerts
    concerts_html = ''
    if concerts:
        c_items = ''
        for con in concerts:
            tour = f' · {escape(safe(con["tour"]))}' if con.get('tour') else ''
            c_items += f'''<div class="concert-item">
              <div class="concert-date">{escape(safe(con["date"]))}</div>
              <div class="concert-venue">{escape(safe(con["venue"]))}{tour}</div>
              <div class="concert-city">{escape(safe(con["city"]))}, {escape(safe(con["country"]))}</div>
            </div>'''
        concerts_html = f'<div class="section"><div class="section-title">Conciertos recientes</div>{c_items}</div>'

    # Charts
    charts_html = ''
    if charts:
        c_items = ''.join(f'''<div class="chart-entry">
          <div><span class="chart-pos">#{c["pos"]}</span> <span style="color:var(--cream-dim);font-size:11px">en {escape(safe(c["chart"]))}</span></div>
          <div class="chart-name">{escape(safe(c["title"]))} ({c["year"]})</div>
        </div>''' for c in charts)
        charts_html = f'<div class="section"><div class="section-title">En los charts</div>{c_items}</div>'

    # Artist image
    img_html = ''
    img_path = safe(artist.get('img'))
    if img_path and os.path.exists(img_path):
        img_html = f'<img src="{escape(img_path)}" alt="{title_esc}" loading="lazy">'
    else:
        img_html = f'<div class="hero-art-placeholder">{escape(name[0])}</div>'

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title_esc} — Mi Biblioteca Musical</title>
{CSS}
</head>
<body>
<nav class="nav">
  <a class="back-btn" href="index.html">← Inicio</a>
  <span class="nav-breadcrumb">Artistas / {title_esc}</span>
</nav>

<div class="hero">
  <div class="hero-art">{img_html}</div>
  <div class="hero-info">
    <div class="artist-label">Artista</div>
    <h1 class="artist-name">{title_esc}</h1>
    {meta_html}
    {tags_html}
    {'<div class="links-row">' + ''.join(ext_links) + '</div>' if ext_links else ''}
  </div>
</div>

<div class="content">
  <main>
    {'<div class="section"><div class="section-title">Biografía</div><div class="bio-text">' + bio_html + '</div></div>' if bio else ''}

    {'<div class="section"><div class="section-title">Discografía (' + str(len(albums)) + ' álbumes)</div>' + albums_html + '</div>' if albums else ''}

    {'<div class="section"><div class="section-title">Canciones (' + str(len(songs)) + ')</div>' + songs_html + '</div>' if songs else ''}

    {concerts_html}
    {charts_html}
  </main>

  <aside>
    {info_card}
    {scores_html}
    {similar_html}
  </aside>
</div>

</body>
</html>"""

    with open(os.path.join(output_dir, filename), 'w', encoding='utf-8') as f:
        f.write(html)

    return filename


def generate_index(conn, output_dir):
    """Copy index.html template - it loads DB dynamically"""
    # The index.html is already designed to work with sql.js
    # We just need to ensure it's in the output directory
    src = os.path.join(os.path.dirname(__file__), 'index.html')
    dst = os.path.join(output_dir, 'index.html')
    if os.path.exists(src) and src != dst:
        import shutil
        shutil.copy2(src, dst)
    print(f"  ✓ index.html copiado")


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 generar_web.py ruta/musica_local.sqlite [carpeta_salida]")
        sys.exit(1)

    db_path = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else 'web_musica'

    if not os.path.exists(db_path):
        print(f"Error: No se encuentra {db_path}")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    conn = sqlite3.connect(db_path)

    c = conn.cursor()
    c.execute("SELECT * FROM artists ORDER BY name COLLATE NOCASE")
    cols = [d[0] for d in c.description]
    artists = [dict(zip(cols, row)) for row in c.fetchall()]

    print(f"Encontrados {len(artists)} artistas.")
    print(f"Generando páginas en '{output_dir}/'...")

    for i, artist in enumerate(artists):
        filename = generate_artist_page(conn, artist, output_dir)
        if (i+1) % 10 == 0 or i+1 == len(artists):
            print(f"  [{i+1}/{len(artists)}] {filename}")

    generate_index(conn, output_dir)
    conn.close()

    print(f"\n✅ Generación completa.")
    print(f"   Páginas de artistas: {len(artists)}")
    print(f"   Carpeta: {output_dir}/")
    print(f"\nPara usar:")
    print(f"  1. Copia {db_path} en {output_dir}/musica_local.sqlite")
    print(f"  2. Abre {output_dir}/index.html en tu navegador")
    print(f"     (o sirve con: python3 -m http.server 8000 --directory {output_dir})")

if __name__ == '__main__':
    main()
