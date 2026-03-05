#!/usr/bin/env python3
"""
Generador de páginas web para la biblioteca musical.

Uso:
  python3 generar_web.py ruta/musica_local.sqlite [carpeta_salida]
  python3 generar_web.py ruta/musica_local.sqlite [carpeta_salida] --export-json

  --export-json  Además de las páginas HTML, genera los JSON para index_json.html
                 (no necesita la base de datos en el navegador)
"""
import sqlite3, sys, os, json, re, shutil
from html import escape

# ─── Helpers ───────────────────────────────────────────────────────────────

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
    try:
        m, s = divmod(int(float(seconds)), 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"
    except: return ''

def q(conn, sql, params=()):
    try:
        c = conn.cursor()
        c.execute(sql, params)
        cols = [d[0] for d in c.description]
        return [dict(zip(cols, row)) for row in c.fetchall()]
    except: return []

def q1(conn, sql, params=()):
    rows = q(conn, sql, params)
    return rows[0] if rows else {}

# ─── Shared CSS ────────────────────────────────────────────────────────────

SHARED_CSS = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;0,900;1,400&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet">
<style>
:root{--bg:#0a0a08;--surface:#111110;--surface2:#1a1a17;--gold:#c9a84c;--gold-dim:#7a6230;--gold-bg:rgba(201,168,76,0.08);--cream:#f0e8d5;--cream-dim:#8a8070;--green:#4caf7d;--red:#c94c4c;--text:#e8e0cc;--border:#2a2a25;}
*{margin:0;padding:0;box-sizing:border-box;}html{scroll-behavior:smooth;}
body{background:var(--bg);color:var(--text);font-family:'DM Mono',monospace;min-height:100vh;overflow-x:hidden;}
body::before{content:'';position:fixed;inset:0;background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.04'/%3E%3C/svg%3E");pointer-events:none;z-index:9999;opacity:.4;}
a{color:inherit;text-decoration:none;}
.nav{padding:16px 40px;border-bottom:1px solid var(--border);display:flex;align-items:center;gap:16px;position:sticky;top:0;background:rgba(10,10,8,.95);backdrop-filter:blur(8px);z-index:100;}
.back-btn{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--gold);border:1px solid var(--gold-dim);padding:7px 14px;transition:all .2s;}
.back-btn:hover{background:var(--gold-bg);}
.nav-breadcrumb{color:var(--cream-dim);font-size:12px;}
.hero{display:grid;grid-template-columns:300px 1fr;border-bottom:1px solid var(--border);}
@media(max-width:700px){.hero{grid-template-columns:1fr;}}
.hero-art{background:var(--surface);position:relative;overflow:hidden;min-height:300px;}
.hero-art img{width:100%;height:100%;object-fit:cover;opacity:.85;display:block;}
.hero-art-placeholder{width:100%;height:100%;min-height:300px;display:flex;align-items:center;justify-content:center;font-family:'Playfair Display',serif;font-size:5rem;color:var(--gold-dim);font-style:italic;}
.hero-info{padding:40px 50px;display:flex;flex-direction:column;justify-content:center;gap:14px;}
.artist-label{font-size:10px;letter-spacing:4px;text-transform:uppercase;color:var(--gold);}
.artist-name{font-family:'Playfair Display',serif;font-size:clamp(2.2rem,5vw,4.2rem);font-weight:900;color:var(--cream);line-height:1;letter-spacing:-1px;}
.artist-meta-row{display:flex;flex-wrap:wrap;gap:16px;}
.meta-chip{font-size:12px;color:var(--cream-dim);}
.meta-chip strong{color:var(--cream);}
.tags-row{display:flex;flex-wrap:wrap;gap:6px;}
.tag{padding:3px 10px;background:var(--gold-bg);border:1px solid var(--gold-dim);font-size:10px;color:var(--gold);letter-spacing:1px;}
.links-row{display:flex;flex-wrap:wrap;gap:6px;}
.ext-link{padding:5px 12px;border:1px solid var(--border);font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--cream-dim);transition:all .2s;}
.ext-link:hover{border-color:var(--gold);color:var(--gold);}
.content{max-width:1280px;margin:0 auto;padding:50px 40px;display:grid;grid-template-columns:1fr 320px;gap:60px;align-items:start;}
@media(max-width:960px){.content{grid-template-columns:1fr;}}
.section{margin-bottom:48px;}
.section-title{font-size:10px;letter-spacing:4px;text-transform:uppercase;color:var(--gold);margin-bottom:18px;padding-bottom:10px;border-bottom:1px solid var(--border);position:relative;display:flex;justify-content:space-between;align-items:center;}
.section-title::after{content:'';position:absolute;bottom:-1px;left:0;width:40px;height:1px;background:var(--gold);}
.section-title span{font-size:11px;color:var(--cream-dim);letter-spacing:1px;font-weight:normal;}
.bio-text{font-size:13px;line-height:1.85;color:var(--cream-dim);}
.bio-text p{margin-bottom:.9em;}
/* DISCOGRAPHY */
.disco-grid{display:flex;flex-direction:column;}
.disco-item{display:grid;grid-template-columns:52px 1fr auto;gap:14px;align-items:center;padding:13px 0;border-bottom:1px solid var(--border);cursor:pointer;transition:all .15s;}
.disco-item:hover{background:rgba(201,168,76,.04);padding-left:6px;}
.disco-item.no-panel{cursor:default;}
.disco-year{font-family:'Playfair Display',serif;font-size:1.05rem;color:var(--gold-dim);font-weight:700;text-align:right;}
.disco-title{font-size:.9rem;font-weight:700;margin-bottom:3px;}
.disco-item.owned .disco-title{color:var(--cream);font-family:'Playfair Display',serif;}
.disco-item:not(.owned) .disco-title{color:var(--cream-dim);opacity:.55;}
.disco-sub{font-size:10px;color:var(--cream-dim);letter-spacing:.5px;}
.disco-badges{display:flex;flex-direction:column;gap:4px;align-items:flex-end;}
.disco-badge{font-size:9px;letter-spacing:1px;padding:2px 7px;border:1px solid;white-space:nowrap;}
.badge-owned{border-color:var(--green);color:var(--green);background:rgba(76,175,125,.08);}
.badge-missing{border-color:var(--border);color:var(--cream-dim);opacity:.5;}
.badge-type{border-color:var(--gold-dim);color:var(--gold-dim);}
/* TRACKLIST */
.tracklist-panel{display:none;background:var(--surface);border-top:1px solid var(--border);}
.tracklist-panel.open{display:block;}
.tl-header{padding:12px 18px;border-bottom:1px solid var(--border);display:flex;justify-content:space-between;align-items:center;}
.tl-header-name{font-family:'Playfair Display',serif;font-size:.85rem;color:var(--cream);font-style:italic;}
.tl-header-info{font-size:10px;color:var(--cream-dim);}
.tl-song{display:grid;grid-template-columns:28px 1fr 52px;gap:10px;align-items:center;padding:8px 18px;border-bottom:1px solid rgba(42,42,37,.4);font-size:12px;transition:background .1s;}
.tl-song:last-child{border-bottom:none;}
.tl-song.has-lyrics{cursor:pointer;}
.tl-song.has-lyrics:hover{background:rgba(201,168,76,.07);}
.tl-song.has-lyrics .tl-title::after{content:'  ♪';color:var(--gold-dim);font-size:10px;}
.tl-num{color:var(--gold-dim);text-align:right;font-size:11px;}
.tl-title{color:var(--cream-dim);}
.tl-dur{color:var(--cream-dim);text-align:right;font-size:11px;}
/* LYRICS MODAL */
.lyrics-modal{display:none;position:fixed;inset:0;background:rgba(0,0,0,.85);z-index:1000;overflow-y:auto;padding:40px 20px;}
.lyrics-modal.open{display:flex;align-items:flex-start;justify-content:center;}
.lyrics-box{background:var(--surface);border:1px solid var(--border);max-width:640px;width:100%;padding:40px;margin-top:20px;}
.lyrics-close{float:right;background:none;border:1px solid var(--border);color:var(--cream-dim);font-family:'DM Mono',monospace;font-size:11px;padding:5px 12px;cursor:pointer;transition:all .2s;letter-spacing:1px;}
.lyrics-close:hover{border-color:var(--gold);color:var(--gold);}
.lyrics-song-title{font-family:'Playfair Display',serif;font-size:1.5rem;color:var(--cream);margin-bottom:4px;font-weight:700;clear:both;padding-top:8px;}
.lyrics-artist{font-size:11px;color:var(--gold);margin-bottom:24px;letter-spacing:1px;}
.lyrics-body{font-size:13px;line-height:2;color:var(--cream-dim);white-space:pre-wrap;}
.lyrics-source{font-size:10px;color:var(--cream-dim);margin-top:16px;letter-spacing:1px;opacity:.5;}
/* FEEDS */
.feed-item{padding:16px 0;border-bottom:1px solid var(--border);}
.feed-meta{font-size:10px;color:var(--gold-dim);letter-spacing:1px;margin-bottom:5px;display:flex;gap:12px;}
.feed-title{font-size:13px;color:var(--cream);margin-bottom:5px;line-height:1.4;}
.feed-title a:hover{color:var(--gold);}
.feed-snippet{font-size:11px;color:var(--cream-dim);line-height:1.6;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden;}
/* SIDEBAR */
.sidebar-card{background:var(--surface);border:1px solid var(--border);padding:20px;margin-bottom:14px;}
.sidebar-card-title{font-size:9px;letter-spacing:3px;text-transform:uppercase;color:var(--gold);margin-bottom:14px;}
.info-row{display:flex;justify-content:space-between;align-items:baseline;padding:7px 0;border-bottom:1px solid var(--border);font-size:12px;gap:10px;}
.info-row:last-child{border-bottom:none;}
.info-key{color:var(--cream-dim);flex-shrink:0;}
.info-val{color:var(--cream);text-align:right;word-break:break-all;font-size:11px;}
.info-val a{color:var(--gold);}
.score-display{text-align:center;padding:6px 0;}
.score-big{font-family:'Playfair Display',serif;font-size:2.8rem;font-weight:900;color:var(--gold);line-height:1;}
.score-label{font-size:10px;color:var(--cream-dim);letter-spacing:2px;margin-top:4px;}
.chart-entry{padding:9px 0;border-bottom:1px solid var(--border);font-size:12px;}
.chart-entry:last-child{border-bottom:none;}
.chart-pos{font-family:'Playfair Display',serif;font-size:1.2rem;color:var(--gold);font-weight:700;}
.chart-name{color:var(--cream-dim);font-size:10px;letter-spacing:.5px;}
.chart-title-txt{color:var(--cream-dim);font-size:11px;margin-top:2px;}
.networks-grid{display:flex;flex-wrap:wrap;gap:5px;}
.net-link{padding:4px 9px;border:1px solid var(--border);font-size:10px;letter-spacing:1px;text-transform:uppercase;color:var(--cream-dim);transition:all .2s;}
.net-link:hover{border-color:var(--gold);color:var(--gold);}
.similar-list{display:flex;flex-direction:column;gap:5px;}
.similar-item{padding:7px 12px;background:var(--surface2);font-size:12px;color:var(--cream-dim);border-left:2px solid var(--border);transition:all .2s;}
.similar-item:hover{border-color:var(--gold);color:var(--cream);}
</style>
"""

# ─── Artist page ────────────────────────────────────────────────────────────

def generate_artist_page(conn, artist, output_dir):
    artist_id = artist['id']
    name = safe(artist['name'], 'Artista')

    # Albums owned
    albums = q(conn, """
        SELECT al.*, am.metascore, am.metacritic_url, aa.critic_score, aa.user_score, aa.aoty_url
        FROM albums al
        LEFT JOIN album_metacritic am ON am.album_id = al.id
        LEFT JOIN album_aoty aa ON aa.album_id = al.id
        WHERE al.artist_id = ?
        ORDER BY CAST(al.year AS INTEGER) ASC
    """, (artist_id,))
    owned_ids = {a['id'] for a in albums}

    # Songs + lyrics
    songs = q(conn, """
        SELECT s.id, s.title, s.track_number, s.album, s.duration, s.has_lyrics,
               sl.spotify_url, sl.youtube_url, sl.preview_url
        FROM songs s
        LEFT JOIN song_links sl ON sl.song_id = s.id
        WHERE s.album_artist = ? OR s.artist = ?
        ORDER BY s.album, s.track_number, s.title
    """, (name, name))
    songs_by_id = {s['id']: s for s in songs}

    lyrics_rows = q(conn, """
        SELECT l.track_id, l.lyrics, l.source
        FROM lyrics l JOIN songs s ON s.id = l.track_id
        WHERE s.album_artist = ? OR s.artist = ?
    """, (name, name))
    lyrics_by_song = {r['track_id']: r for r in lyrics_rows}

    songs_by_album = {}
    for s in songs:
        songs_by_album.setdefault(safe(s.get('album')).lower(), []).append(s)

    # Discogs full disco
    discogs_disco = q(conn, """
        SELECT * FROM discogs_discography
        WHERE artist_id = ? AND type IN ('master','release','single','ep')
        ORDER BY year ASC NULLS LAST, album_name ASC
    """, (artist_id,))
    total_discogs = len(discogs_disco)
    owned_in_discogs = sum(1 for d in discogs_disco if d.get('album_id') and d['album_id'] in owned_ids)

    # Networks / social
    networks = q1(conn, "SELECT * FROM artists_networks WHERE artist_id = ?", (artist_id,))

    # RYM
    rym = q1(conn, "SELECT * FROM rym_artists WHERE artist_id = ?", (artist_id,))

    # Discogs info
    discogs_info = q1(conn, "SELECT * FROM artists_discogs_info WHERE artist_id = ?", (artist_id,))

    # Concerts
    concerts = q(conn, """
        SELECT eventDate, venue_name, city_name, country_name, tour, url
        FROM artists_setlistfm WHERE artist_id = ?
        ORDER BY eventDate DESC LIMIT 12
    """, (artist_id,))

    # Scrobbles
    scrobbles = (q1(conn, "SELECT COUNT(*) as n FROM scrobbles WHERE artist_id=?", (artist_id,)) or {}).get('n', 0) or 0

    # Feeds (artist direct + menciones + albums)
    feeds = q(conn, """
        SELECT f.id, f.feed_name, f.post_title, f.post_url, f.post_date, f.content, f.entity_type
        FROM feeds f
        WHERE (f.entity_type='artist' AND f.entity_id=?)
           OR f.id IN (SELECT feed_id FROM menciones WHERE artist_id=?)
           OR (f.entity_type='album' AND f.entity_id IN (SELECT id FROM albums WHERE artist_id=?))
        ORDER BY f.post_date DESC LIMIT 30
    """, (artist_id, artist_id, artist_id))

    # Charts
    charts = q(conn, """
        SELECT 'Billboard Hot 100' as chart, título as title, CAST(año AS TEXT) as year, posición_pico as pos
        FROM billboard_hot100_topten WHERE artist_id=?
        UNION ALL
        SELECT 'Billboard Year-End', título, CAST(año AS TEXT), posición FROM billboard_yearend_singles WHERE artist_id=?
        UNION ALL
        SELECT 'Billboard Country Albums', álbum, CAST(año AS TEXT), posición FROM billboard_country_albums WHERE artist_id=?
        UNION ALL
        SELECT 'UK Singles', título, CAST(año AS TEXT), posición FROM uk_charts_singles WHERE artist_id=?
        UNION ALL
        SELECT 'NME Chart', single, CAST(año AS TEXT), 1 FROM nme_charts WHERE artist_id=?
        UNION ALL
        SELECT 'Spain Singles', título, CAST(año AS TEXT), posición FROM spain_charts_singles WHERE artist_id=?
        ORDER BY year DESC LIMIT 15
    """, (artist_id,)*6)

    total_lyrics = len(lyrics_by_song)
    total_feeds = len(feeds)

    # ── Bio ──
    bio = safe(artist.get('bio')) or safe(rym.get('biography')) or safe(discogs_info.get('profile')) or ''
    if len(bio) > 4000: bio = bio[:4000] + '…'
    bio_html = ''.join(f'<p>{escape(p.strip())}</p>' for p in bio.split('\n') if p.strip())

    # ── Tags ──
    tags_raw = safe(artist.get('tags'))
    tags_html = ''
    if tags_raw:
        tags = [t.strip() for t in tags_raw.split(',') if t.strip()][:10]
        tags_html = '<div class="tags-row">' + ''.join(f'<span class="tag">{escape(t)}</span>' for t in tags) + '</div>'

    # ── Hero links ──
    hero_links = []
    for field, net_key, label in [
        ('spotify_url','spotify','Spotify'),('youtube_url','youtube','YouTube'),
        ('lastfm_url','lastfm','Last.fm'),('bandcamp_url','bandcamp','Bandcamp'),
        ('wikipedia_url','wikipedia','Wikipedia'),('website',None,'Web'),
        ('musicbrainz_url',None,'MusicBrainz'),('discogs_url','discogs','Discogs'),
    ]:
        url = safe(artist.get(field)) or (safe(networks.get(net_key)) if net_key else '')
        if url:
            hero_links.append(f'<a class="ext-link" href="{escape(url)}" target="_blank" rel="noopener">{label}</a>')

    # ── Meta ──
    origin = safe(artist.get('origin') or artist.get('origen'))
    meta_parts = []
    if origin: meta_parts.append(f'<span class="meta-chip"><strong>{escape(origin)}</strong></span>')
    if artist.get('formed_year'): meta_parts.append(f'<span class="meta-chip">est. <strong>{artist["formed_year"]}</strong></span>')
    if albums: meta_parts.append(f'<span class="meta-chip"><strong>{len(albums)}</strong> álbumes en colección</span>')
    if songs: meta_parts.append(f'<span class="meta-chip"><strong>{len(songs)}</strong> canciones</span>')

    # ── Lyrics JSON (embedded) ──
    lyrics_data = {}
    for sid, lrow in lyrics_by_song.items():
        s = songs_by_id.get(sid, {})
        lyrics_data[str(sid)] = {'lyrics': safe(lrow.get('lyrics')), 'source': safe(lrow.get('source')), 'title': safe(s.get('title')), 'album': safe(s.get('album'))}
    lyrics_js = json.dumps(lyrics_data, ensure_ascii=False)

    # ── Discography HTML ──
    disco_html = ''
    if discogs_disco or albums:
        count_label = f'{owned_in_discogs}/{total_discogs} en Discogs · {len(albums)} en colección' if total_discogs else f'{len(albums)} en colección'
        disco_html = f'<div class="section"><div class="section-title">Discografía <span>{count_label}</span></div><div class="disco-grid">'

        items_html = ''
        if discogs_disco:
            for d in discogs_disco:
                disc_name = safe(d.get('release_title') or d.get('album_name'))
                disc_year = safe(d.get('year') or (safe(d.get('released',''))[:4]))
                disc_type = safe(d.get('type',''))
                disc_fmt  = safe(d.get('format',''))
                is_owned  = bool(d.get('album_id') and d['album_id'] in owned_ids)
                owned_cls = 'owned' if is_owned else ''

                # Build tracklist
                tl_html = ''
                panel_id = f"tl_{d['id']}"

                if is_owned and d.get('album_id'):
                    alb_obj = next((a for a in albums if a['id'] == d['album_id']), None)
                    alb_key = safe(alb_obj.get('name') if alb_obj else disc_name).lower()
                    alb_songs = songs_by_album.get(alb_key, [])
                    if alb_songs:
                        tl_rows = ''
                        for s in alb_songs:
                            hl = 'has-lyrics' if s['id'] in lyrics_by_song else ''
                            la = f'data-song-id="{s["id"]}"' if hl else ''
                            tl_rows += f'<div class="tl-song {hl}" {la}><span class="tl-num">{safe(s.get("track_number"))}</span><span class="tl-title">{escape(safe(s.get("title"),"—"))}</span><span class="tl-dur">{format_duration(s.get("duration"))}</span></div>'
                        sub = ' · '.join(filter(None,[safe(alb_obj.get('genre','') if alb_obj else ''), safe(alb_obj.get('label','') if alb_obj else '')]))
                        tl_html = f'<div class="tracklist-panel" id="{panel_id}"><div class="tl-header"><span class="tl-header-name">{escape(disc_name)}</span><span class="tl-header-info">{escape(sub)}</span></div>{tl_rows}</div>'
                elif not is_owned:
                    tl_data = parse_json_field(d.get('tracklist'))
                    if tl_data:
                        tl_rows = ''
                        for t in tl_data[:40]:
                            if isinstance(t, dict):
                                tl_rows += f'<div class="tl-song"><span class="tl-num">{escape(safe(t.get("position","")))}</span><span class="tl-title">{escape(safe(t.get("title","—")))}</span><span class="tl-dur">{escape(safe(t.get("duration","")))}</span></div>'
                        if tl_rows:
                            tl_html = f'<div class="tracklist-panel" id="{panel_id}"><div class="tl-header"><span class="tl-header-name">{escape(disc_name)}</span><span class="tl-header-info">Discogs tracklist</span></div>{tl_rows}</div>'

                has_panel = '1' if tl_html else '0'
                no_panel_cls = '' if tl_html else 'no-panel'
                badge = '<span class="disco-badge badge-owned">EN COLECCIÓN</span>' if is_owned else '<span class="disco-badge badge-missing">no tengo</span>'
                type_badge = f'<span class="disco-badge badge-type">{escape(disc_type.upper())}</span>' if disc_type and disc_type != 'master' else ''

                items_html += f'''<div class="disco-item {owned_cls} {no_panel_cls}" onclick="toggleTL('{panel_id}','{has_panel}',event)">
  <div class="disco-year">{escape(disc_year)}</div>
  <div><div class="disco-title">{escape(disc_name)}</div><div class="disco-sub">{escape(disc_fmt)}</div></div>
  <div class="disco-badges">{badge}{type_badge}</div>
</div>{tl_html}'''
        else:
            for alb in albums:
                akey = safe(alb.get('name')).lower()
                alb_songs = songs_by_album.get(akey, [])
                panel_id = f"tl_a{alb['id']}"
                tl_html = ''
                if alb_songs:
                    tl_rows = ''.join(
                        f'<div class="tl-song {"has-lyrics" if s["id"] in lyrics_by_song else ""}" {"data-song-id="+repr(s["id"]) if s["id"] in lyrics_by_song else ""}><span class="tl-num">{safe(s.get("track_number"))}</span><span class="tl-title">{escape(safe(s.get("title"),"—"))}</span><span class="tl-dur">{format_duration(s.get("duration"))}</span></div>'
                        for s in alb_songs)
                    tl_html = f'<div class="tracklist-panel" id="{panel_id}"><div class="tl-header"><span class="tl-header-name">{escape(safe(alb.get("name")))}</span></div>{tl_rows}</div>'
                has_panel = '1' if tl_html else '0'
                no_cls = '' if tl_html else 'no-panel'
                items_html += f'''<div class="disco-item owned {no_cls}" onclick="toggleTL('{panel_id}','{has_panel}',event)">
  <div class="disco-year">{escape(safe(alb.get("year"),"?"))}</div>
  <div><div class="disco-title">{escape(safe(alb.get("name"),"—"))}</div><div class="disco-sub">{escape(safe(alb.get("genre"),""))}</div></div>
  <div class="disco-badges"><span class="disco-badge badge-owned">EN COLECCIÓN</span></div>
</div>{tl_html}'''

        disco_html += items_html + '</div></div>'

    # ── Feeds HTML ──
    feeds_html = ''
    if feeds:
        f_items = ''
        for fd in feeds:
            date_str = safe(fd.get('post_date',''))[:10]
            src = escape(safe(fd.get('feed_name','')))
            title = safe(fd.get('post_title',''))
            url = safe(fd.get('post_url',''))
            snippet = safe(fd.get('content',''))[:280].replace('\n',' ')
            title_html = f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(title)}</a>' if url else escape(title)
            f_items += f'<div class="feed-item"><div class="feed-meta"><span>{date_str}</span><span>{src}</span></div><div class="feed-title">{title_html}</div>{"<div class=feed-snippet>"+escape(snippet)+"</div>" if snippet else ""}</div>'
        feeds_html = f'<div class="section"><div class="section-title">Noticias y feeds <span>{total_feeds}</span></div>{f_items}</div>'

    # ── Sidebar: Info ──
    ir = ''
    def row(key, val, url=None):
        nonlocal ir
        if not val: return
        vhtml = f'<a href="{escape(url)}" target="_blank">{escape(str(val))}</a>' if url else escape(str(val))
        ir += f'<div class="info-row"><span class="info-key">{key}</span><span class="info-val">{vhtml}</span></div>'

    row('Origen', origin)
    row('Fundación', safe(artist.get('formed_year')))
    aliases = safe(artist.get('aliases'))
    if aliases: row('Alias', aliases[:80])
    member_of = safe(artist.get('member_of'))
    if member_of: row('Miembro de', member_of[:80])
    if discogs_info.get('realname'): row('Nombre real', safe(discogs_info['realname']))
    if rym.get('birth_date'): row('Nacimiento', safe(rym['birth_date']))
    if rym.get('birth_place'): row('Lugar', safe(rym['birth_place']))
    if rym.get('death_date'): row('Fallecido', safe(rym['death_date']))
    if total_discogs:
        row('Discografía Discogs', f'{owned_in_discogs} tengo / {total_discogs} total')
    elif albums:
        row('Álbumes en colección', str(len(albums)))
    if total_feeds: row('Feeds / noticias', str(total_feeds))
    if total_lyrics: row('Letras disponibles', str(total_lyrics))
    if scrobbles: row('Scrobbles', f'{int(scrobbles):,}')

    info_card = f'<div class="sidebar-card"><div class="sidebar-card-title">Información</div>{ir}</div>' if ir else ''

    # Sidebar: RYM score
    rym_html = ''
    if rym.get('avg_rating'):
        rym_url = safe(rym.get('rym_url',''))
        lo = f'<a href="{escape(rym_url)}" target="_blank">' if rym_url else ''
        lc = '</a>' if rym_url else ''
        rym_html = f'<div class="sidebar-card"><div class="sidebar-card-title">RateYourMusic</div><div class="score-display">{lo}<div class="score-big">{float(rym["avg_rating"]):.2f}</div>{lc}<div class="score-label">{int(rym.get("rating_count",0)):,} valoraciones</div></div></div>'

    # Sidebar: Charts
    charts_html = ''
    if charts:
        c_items = ''.join(f'<div class="chart-entry"><div><span class="chart-pos">#{c["pos"]}</span> <span class="chart-name">{escape(safe(c["chart"]))}</span></div><div class="chart-title-txt">{escape(safe(c["title"]))} ({escape(safe(c["year"]))})</div></div>' for c in charts)
        charts_html = f'<div class="sidebar-card"><div class="sidebar-card-title">Charts</div>{c_items}</div>'

    # Sidebar: Networks
    net_fields = [
        ('facebook','Facebook'),('twitter','Twitter/X'),('instagram','Instagram'),
        ('mastodon','Mastodon'),('bluesky','Bluesky'),('youtube','YouTube'),
        ('spotify','Spotify'),('bandcamp','Bandcamp'),('soundcloud','SoundCloud'),
        ('lastfm','Last.fm'),('rateyourmusic','RYM'),('discogs','Discogs'),
        ('allmusic','AllMusic'),('setlist_fm','Setlist.fm'),('who_sampled','WhoSampled'),
        ('resident_advisor','RA'),('genius','Genius'),('boomkat','Boomkat'),
        ('juno','Juno'),('progarchives','ProgArchives'),('imdb','IMDb'),
        ('vimeo','Vimeo'),('wikipedia','Wikipedia'),
    ]
    net_links = [f'<a class="net-link" href="{escape(safe(networks.get(f,"")))}\" target="_blank" rel="noopener">{lbl}</a>' for f, lbl in net_fields if safe(networks.get(f,''))]
    net_html = f'<div class="sidebar-card"><div class="sidebar-card-title">Redes y plataformas</div><div class="networks-grid">{"".join(net_links)}</div></div>' if net_links else ''

    # Sidebar: Similar
    similar_raw = safe(artist.get('similar_artists'))
    similar = [s.strip() for s in similar_raw.split(',') if s.strip()][:8] if similar_raw else []
    similar_html = ''
    if similar:
        items = ''.join(f'<div class="similar-item">{escape(s)}</div>' for s in similar)
        similar_html = f'<div class="sidebar-card"><div class="sidebar-card-title">Artistas similares</div><div class="similar-list">{items}</div></div>'

    # Hero image
    img_path = safe(artist.get('img'))
    img_html = f'<img src="{escape(img_path)}" alt="{escape(name)}" loading="lazy">' if img_path and os.path.exists(img_path) else f'<div class="hero-art-placeholder">{escape(name[0].upper())}</div>'

    title_esc = escape(name)
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title_esc} — Mi Biblioteca Musical</title>
{SHARED_CSS}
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
    {"<div class='artist-meta-row'>"+"".join(meta_parts)+"</div>" if meta_parts else ""}
    {tags_html}
    {"<div class='links-row'>"+"".join(hero_links)+"</div>" if hero_links else ""}
  </div>
</div>
<div class="content">
  <main>
    {"<div class='section'><div class='section-title'>Biografía</div><div class='bio-text'>"+bio_html+"</div></div>" if bio_html else ""}
    {disco_html}
    {feeds_html}
  </main>
  <aside>
    {info_card}
    {rym_html}
    {charts_html}
    {net_html}
    {similar_html}
  </aside>
</div>

<div class="lyrics-modal" id="lyricsModal">
  <div class="lyrics-box">
    <button class="lyrics-close" onclick="closeLyrics()">✕ cerrar</button>
    <div class="lyrics-song-title" id="lyricsSongTitle"></div>
    <div class="lyrics-artist" id="lyricsArtist">{title_esc}</div>
    <div class="lyrics-body" id="lyricsBody"></div>
    <div class="lyrics-source" id="lyricsSource"></div>
  </div>
</div>

<script>
const LYRICS={lyrics_js};
function toggleTL(id,has,e){{
  if(has==='0')return;
  const p=document.getElementById(id);if(!p)return;
  const open=p.classList.contains('open');
  document.querySelectorAll('.tracklist-panel.open').forEach(x=>x.classList.remove('open'));
  if(!open)p.classList.add('open');
}}
document.addEventListener('click',function(e){{
  const s=e.target.closest('.tl-song.has-lyrics');if(!s)return;
  e.stopPropagation();
  const sid=s.dataset.songId;if(!sid||!LYRICS[sid])return;
  const d=LYRICS[sid];
  document.getElementById('lyricsSongTitle').textContent=d.title||'—';
  document.getElementById('lyricsBody').textContent=d.lyrics||'';
  document.getElementById('lyricsSource').textContent=d.source?'Fuente: '+d.source:'';
  document.getElementById('lyricsModal').classList.add('open');
}});
function closeLyrics(){{document.getElementById('lyricsModal').classList.remove('open');}}
document.getElementById('lyricsModal').addEventListener('click',function(e){{if(e.target===this)closeLyrics();}});
document.addEventListener('keydown',e=>{{if(e.key==='Escape')closeLyrics();}});
</script>
</body></html>"""

    filename = artist_filename(artist_id, name)
    with open(os.path.join(output_dir, filename), 'w', encoding='utf-8') as f:
        f.write(html)
    return filename


# ─── JSON export ────────────────────────────────────────────────────────────

def export_json(conn, output_dir):
    data_dir = os.path.join(output_dir, 'data')
    os.makedirs(data_dir, exist_ok=True)

    artists_raw = q(conn, """
        SELECT a.id, a.name, a.origin, a.origen, a.formed_year, a.tags,
               COUNT(DISTINCT al.id) as album_count,
               COUNT(DISTINCT s.id) as song_count
        FROM artists a
        LEFT JOIN albums al ON al.artist_id=a.id
        LEFT JOIN songs s ON (s.album_artist=a.name OR s.artist=a.name)
        GROUP BY a.id ORDER BY a.name COLLATE NOCASE
    """)
    artists_json = [{'id':a['id'],'name':safe(a['name']),'origin':safe(a.get('origin') or a.get('origen')),'formed_year':a.get('formed_year'),'tags':safe(a.get('tags')),'album_count':a.get('album_count',0),'song_count':a.get('song_count',0),'page':artist_filename(a['id'],safe(a['name']))} for a in artists_raw]

    albums_raw = q(conn, "SELECT al.name,al.year,al.genre,al.artist_id,a.name as aname,a.id as aid FROM albums al JOIN artists a ON a.id=al.artist_id ORDER BY al.year DESC")
    albums_json = [{'artist_id':r['artist_id'],'artist_name':safe(r['aname']),'name':safe(r['name']),'year':safe(r['year']),'genre':safe(r['genre']),'page':artist_filename(r['aid'],safe(r['aname']))} for r in albums_raw]

    songs_raw = q(conn, "SELECT s.title,s.album,s.album_artist,s.artist,a.id as aid,a.name as aname FROM songs s LEFT JOIN artists a ON (a.name=s.album_artist OR a.name=s.artist) WHERE a.id IS NOT NULL GROUP BY s.title,a.id ORDER BY s.title COLLATE NOCASE")
    songs_json = [{'artist_id':r['aid'],'artist_name':safe(r['aname']),'title':safe(r['title']),'album':safe(r['album']),'page':artist_filename(r['aid'],safe(r['aname']))} for r in songs_raw if r.get('aid')]

    meta = {'total_artists':len(artists_json),'total_albums':len(albums_json),'total_songs':len(songs_json)}

    for fname, data in [('artists.json',artists_json),('albums.json',albums_json),('songs.json',songs_json),('meta.json',meta)]:
        path = os.path.join(data_dir, fname)
        with open(path,'w',encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',',':'))
        count = len(data) if isinstance(data,list) else '—'
        print(f"  ✓ data/{fname}  ({count})")

    return meta


# ─── index_json.html ────────────────────────────────────────────────────────

INDEX_JSON_HTML = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Mi Biblioteca Musical</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;0,900;1,400&family=DM+Mono:wght@300;400;500&display=swap" rel="stylesheet">
<style>
:root{--bg:#0a0a08;--surface:#111110;--gold:#c9a84c;--gold-dim:#7a6230;--cream:#f0e8d5;--cream-dim:#8a8070;--text:#e8e0cc;--border:#2a2a25;}
*{margin:0;padding:0;box-sizing:border-box;}
body{background:var(--bg);color:var(--text);font-family:'DM Mono',monospace;min-height:100vh;overflow-x:hidden;}
body::before{content:'';position:fixed;inset:0;background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noise'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noise)' opacity='0.04'/%3E%3C/svg%3E");pointer-events:none;z-index:9999;opacity:.4;}
a{color:inherit;text-decoration:none;}
header{border-bottom:1px solid var(--border);padding:60px 0 40px;text-align:center;position:relative;}
header::after{content:'';position:absolute;bottom:-1px;left:50%;transform:translateX(-50%);width:120px;height:2px;background:var(--gold);}
.lbl{font-size:10px;letter-spacing:4px;text-transform:uppercase;color:var(--gold);margin-bottom:20px;}
h1{font-family:'Playfair Display',serif;font-size:clamp(3rem,8vw,7rem);font-weight:900;line-height:.9;color:var(--cream);letter-spacing:-2px;}
h1 em{font-style:italic;color:var(--gold);}
.stats{display:flex;justify-content:center;gap:60px;padding:30px;border-bottom:1px solid var(--border);flex-wrap:wrap;}
.stat{text-align:center;opacity:0;animation:fadeUp .6s ease forwards;}
.stat:nth-child(1){animation-delay:.1s}.stat:nth-child(2){animation-delay:.2s}.stat:nth-child(3){animation-delay:.3s}
.stat-n{font-family:'Playfair Display',serif;font-size:3rem;font-weight:700;color:var(--gold);line-height:1;}
.stat-l{font-size:10px;letter-spacing:3px;text-transform:uppercase;color:var(--cream-dim);margin-top:6px;}
.search-sec{max-width:800px;margin:60px auto;padding:0 30px;}
.hint{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--gold-dim);margin-bottom:16px;}
#searchInput{width:100%;background:var(--surface);border:1px solid var(--border);padding:20px 24px;font-family:'DM Mono',monospace;font-size:16px;color:var(--cream);outline:none;transition:border-color .2s;}
#searchInput::placeholder{color:var(--cream-dim);opacity:.5;}
#searchInput:focus{border-color:var(--gold);}
.modes{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap;}
.mode{padding:6px 14px;font-size:11px;letter-spacing:1px;border:1px solid var(--border);cursor:pointer;background:transparent;color:var(--cream-dim);font-family:'DM Mono',monospace;transition:all .2s;}
.mode:hover,.mode.active{border-color:var(--gold);color:var(--gold);background:rgba(201,168,76,.08);}
.mode-ind{font-size:11px;color:var(--gold);margin-top:10px;min-height:18px;letter-spacing:1px;}
#results{max-width:800px;margin:0 auto;padding:0 30px 80px;}
.res-hdr{font-size:10px;letter-spacing:3px;text-transform:uppercase;color:var(--cream-dim);margin-bottom:20px;padding-bottom:10px;border-bottom:1px solid var(--border);}
.ri{display:flex;align-items:flex-start;gap:20px;padding:20px 0;border-bottom:1px solid var(--border);text-decoration:none;color:inherit;transition:all .2s;position:relative;}
.ri::before{content:'';position:absolute;left:-30px;top:0;bottom:0;width:2px;background:var(--gold);transform:scaleY(0);transition:transform .2s;}
.ri:hover::before{transform:scaleY(1);}
.ri:hover{padding-left:10px;}
.ri-idx{font-size:11px;color:var(--gold-dim);min-width:28px;padding-top:4px;}
.ri-body{flex:1;}
.ri-artist{font-family:'Playfair Display',serif;font-size:1.3rem;color:var(--cream);font-weight:700;margin-bottom:4px;}
.ri-meta{font-size:11px;color:var(--cream-dim);}
.ri-match{font-size:11px;color:var(--gold);margin-top:4px;}
.ri-arr{color:var(--gold-dim);font-size:18px;align-self:center;transition:transform .2s,color .2s;}
.ri:hover .ri-arr{transform:translateX(4px);color:var(--gold);}
.tag-b{display:inline-block;padding:2px 8px;background:rgba(201,168,76,.1);border:1px solid var(--gold-dim);font-size:10px;color:var(--gold);letter-spacing:1px;margin-right:4px;}
.empty{text-align:center;padding:60px;color:var(--cream-dim);font-size:13px;}
.empty .big{font-family:'Playfair Display',serif;font-size:4rem;color:var(--border);display:block;margin-bottom:16px;}
.loading{text-align:center;padding:60px;color:var(--gold-dim);font-size:12px;letter-spacing:2px;}
@keyframes fadeUp{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
mark{background:rgba(201,168,76,.25);color:var(--gold);}
</style>
</head>
<body>
<header>
  <div class="lbl">Colección Personal</div>
  <h1>Mi <em>Música</em></h1>
</header>
<div class="stats">
  <div class="stat"><div class="stat-n" id="sA">—</div><div class="stat-l">Artistas</div></div>
  <div class="stat"><div class="stat-n" id="sB">—</div><div class="stat-l">Álbumes</div></div>
  <div class="stat"><div class="stat-n" id="sS">—</div><div class="stat-l">Canciones</div></div>
</div>
<div class="search-sec">
  <div class="hint">Buscar en la colección</div>
  <input type="text" id="searchInput" placeholder="Escribe un artista, álbum o canción…" autocomplete="off" spellcheck="false">
  <div class="modes">
    <button class="mode active" data-mode="artist">Artista</button>
    <button class="mode" data-mode="album">--album</button>
    <button class="mode" data-mode="cancion">--cancion</button>
  </div>
  <div class="mode-ind" id="modeInd">Buscando por nombre de artista</div>
</div>
<div id="results"><div class="loading">Cargando datos…</div></div>
<script>
const LABELS={artist:'Buscando por nombre de artista',album:'Buscando por título de álbum → artista',cancion:'Buscando por título de canción → artista'};
let D={artists:[],albums:[],songs:[]},mode='artist',loaded=false,st=null;
function anim(id,n){const el=document.getElementById(id);let v=0;const step=n/50;const iv=setInterval(()=>{v=Math.min(v+step,n);el.textContent=Math.round(v).toLocaleString('es');if(v>=n)clearInterval(iv);},16);}
async function load(){
  try{
    const[meta,artists,albums,songs]=await Promise.all(['meta','artists','albums','songs'].map(f=>fetch('data/'+f+'.json').then(r=>r.json())));
    D={artists,albums,songs};loaded=true;
    anim('sA',meta.total_artists);anim('sB',meta.total_albums);anim('sS',meta.total_songs);
    document.getElementById('results').innerHTML='';
    document.getElementById('searchInput').focus();
  }catch(e){document.getElementById('results').innerHTML='<div class="empty"><span class="big">!</span>No se encuentran los archivos JSON en <strong>data/</strong>.<br>Ejecuta el script con <code>--export-json</code></div>';}
}
document.querySelectorAll('.mode').forEach(b=>{b.addEventListener('click',()=>{
  document.querySelectorAll('.mode').forEach(x=>x.classList.remove('active'));b.classList.add('active');mode=b.dataset.mode;
  document.getElementById('modeInd').textContent=LABELS[mode];
  const inp=document.getElementById('searchInput');
  let v=inp.value.replace(/^--(album|cancion)\\s*/i,'').trim();
  if(mode==='album')inp.value='--album '+v;else if(mode==='cancion')inp.value='--cancion '+v;else inp.value=v;
  search();
});});
function parse(v){const am=v.match(/^--album\\s+(.*)/i),cm=v.match(/^--cancion\\s+(.*)/i);if(am)return{m:'album',q:am[1].trim()};if(cm)return{m:'cancion',q:cm[1].trim()};return{m:mode,q:v.trim()};}
function hl(t,q){if(!t)return '';return t.replace(new RegExp('('+q.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&')+')','gi'),'<mark>$1</mark>');}
document.getElementById('searchInput').addEventListener('input',()=>{clearTimeout(st);st=setTimeout(search,150);});
function search(){
  if(!loaded)return;
  const raw=document.getElementById('searchInput').value;
  const{m,q}=parse(raw);
  document.querySelectorAll('.mode').forEach(b=>b.classList.toggle('active',b.dataset.mode===m));
  document.getElementById('modeInd').textContent=LABELS[m];
  if(!q||q.length<2){document.getElementById('results').innerHTML='';return;}
  const lq=q.toLowerCase();let rows,html='';
  if(m==='artist'){
    rows=D.artists.filter(a=>a.name.toLowerCase().includes(lq)).slice(0,30);
    if(!rows.length){document.getElementById('results').innerHTML='<div class="empty"><span class="big">∅</span>Sin resultados</div>';return;}
    html='<div class="res-hdr">'+rows.length+' resultado'+(rows.length!==1?'s':'')+'</div>';
    rows.forEach((r,i)=>{
      const p=[r.origin,r.formed_year,r.album_count?r.album_count+' álbumes':null].filter(Boolean).join(' · ');
      const tags=r.tags?r.tags.split(',').slice(0,3).map(t=>'<span class="tag-b">'+t.trim()+'</span>').join(''):'';
      html+=`<a class="ri" href="${r.page}"><span class="ri-idx">${String(i+1).padStart(2,'0')}</span><div class="ri-body"><div class="ri-artist">${hl(r.name,q)}</div><div class="ri-meta">${p}</div>${tags?'<div class="ri-match">'+tags+'</div>':''}</div><span class="ri-arr">→</span></a>`;
    });
  }else if(m==='album'){
    rows=D.albums.filter(a=>a.name.toLowerCase().includes(lq)).slice(0,30);
    if(!rows.length){document.getElementById('results').innerHTML='<div class="empty"><span class="big">∅</span>Sin resultados</div>';return;}
    html='<div class="res-hdr">'+rows.length+' resultado'+(rows.length!==1?'s':'')+'</div>';
    rows.forEach((r,i)=>{
      const m2=[r.year,r.genre].filter(Boolean).join(' · ');
      html+=`<a class="ri" href="${r.page}"><span class="ri-idx">${String(i+1).padStart(2,'0')}</span><div class="ri-body"><div class="ri-artist">${r.artist_name}</div><div class="ri-meta">${hl(r.name,q)}${m2?' · '+m2:''}</div><div class="ri-match">↳ ver artista</div></div><span class="ri-arr">→</span></a>`;
    });
  }else{
    rows=D.songs.filter(s=>s.title.toLowerCase().includes(lq)).slice(0,30);
    if(!rows.length){document.getElementById('results').innerHTML='<div class="empty"><span class="big">∅</span>Sin resultados</div>';return;}
    html='<div class="res-hdr">'+rows.length+' resultado'+(rows.length!==1?'s':'')+'</div>';
    rows.forEach((r,i)=>{
      html+=`<a class="ri" href="${r.page}"><span class="ri-idx">${String(i+1).padStart(2,'0')}</span><div class="ri-body"><div class="ri-artist">${r.artist_name}</div><div class="ri-meta">${hl(r.title,q)}${r.album?' · '+r.album:''}</div><div class="ri-match">↳ ver artista</div></div><span class="ri-arr">→</span></a>`;
    });
  }
  document.getElementById('results').innerHTML=html;
}
load();
</script>
</body></html>"""


# ─── Main ───────────────────────────────────────────────────────────────────

def main():
    args = sys.argv[1:]
    export_json_flag = '--export-json' in args
    args = [a for a in args if a != '--export-json']

    if not args:
        print("Uso: python3 generar_web.py ruta/musica_local.sqlite [carpeta_salida] [--export-json]")
        sys.exit(1)

    db_path = args[0]
    output_dir = args[1] if len(args) > 1 else 'web_musica'

    if not os.path.exists(db_path):
        print(f"Error: No se encuentra '{db_path}'")
        sys.exit(1)

    os.makedirs(output_dir, exist_ok=True)
    conn = sqlite3.connect(db_path)

    artists_raw = q(conn, "SELECT * FROM artists ORDER BY name COLLATE NOCASE")
    print(f"Encontrados {len(artists_raw)} artistas.")
    print(f"Generando páginas en '{output_dir}/'...")

    for i, artist in enumerate(artists_raw):
        try:
            filename = generate_artist_page(conn, artist, output_dir)
        except Exception as e:
            print(f"  [ERROR] {safe(artist.get('name','?'))}: {e}")
            filename = '(error)'
        if (i+1) % 25 == 0 or i+1 == len(artists_raw):
            print(f"  [{i+1}/{len(artists_raw)}] {filename}")

    # Copy index.html
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
    dst = os.path.join(output_dir, 'index.html')
    if os.path.exists(src) and os.path.abspath(src) != os.path.abspath(dst):
        shutil.copy2(src, dst)
        print("  ✓ index.html copiado")

    if export_json_flag:
        print("\nExportando JSON para index_json.html...")
        meta = export_json(conn, output_dir)
        with open(os.path.join(output_dir, 'index_json.html'), 'w', encoding='utf-8') as f:
            f.write(INDEX_JSON_HTML)
        print(f"  ✓ index_json.html generado")
        print(f"\n  Total: {meta['total_artists']} artistas · {meta['total_albums']} álbumes · {meta['total_songs']} canciones")

    conn.close()
    print(f"\n✅ Listo → {output_dir}/")
    print(f"\nCómo servir:")
    print(f"  cd {output_dir} && python3 -m http.server 8080")
    print(f"  → http://localhost:8080/index.html       (SQLite en browser)")
    if export_json_flag:
        print(f"  → http://localhost:8080/index_json.html  (JSON, sin SQLite)")

if __name__ == '__main__':
    main()
