from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, flash
from tor_manager import TorManager
from crawler import DarkWebCrawler
from database import Database
import threading
import time
import csv
import io

app = Flask(__name__)
app.secret_key = 'sua_chave_secreta_aqui'  # Necessário para flash messages

db = Database()
tor_manager = TorManager()
crawler = DarkWebCrawler(tor_manager, db)
crawler_thread = None
crawler_running = False

@app.route('/')
def index():
    keywords = db.get_all_keywords()
    urls = db.get_all_urls()
    results = db.get_recent_results(20)
    tor_status = tor_manager.check_tor_status()
    
    return render_template('index.html', 
                         keywords=keywords,
                         urls=urls,
                         results=results,
                         tor_status=tor_status,
                         crawler_running=crawler_running)

@app.route('/toggle_tor', methods=['POST'])
def toggle_tor():
    if tor_manager.check_tor_status():
        success = tor_manager.stop_tor()
        if success:
            flash('Tor parado com sucesso', 'success')
        else:
            flash('Erro ao parar Tor', 'error')
    else:
        success = tor_manager.start_tor()
        if success:
            flash('Tor iniciado com sucesso', 'success')
        else:
            flash('Erro ao iniciar Tor', 'error')
    
    return redirect(url_for('index'))

@app.route('/add_keyword', methods=['POST'])
def add_keyword():
    keyword = request.form.get('keyword')
    if keyword:
        db.add_keyword(keyword)
        flash('Palavra-chave adicionada com sucesso', 'success')
    else:
        flash('Erro ao adicionar palavra-chave', 'error')
    return redirect(url_for('index'))

@app.route('/delete_keyword/<int:keyword_id>', methods=['POST'])
def delete_keyword(keyword_id):
    db.delete_keyword(keyword_id)
    flash('Palavra-chave removida com sucesso', 'success')
    return redirect(url_for('index'))

@app.route('/add_url', methods=['POST'])
def add_url():
    url = request.form.get('url')
    if url and '.onion' in url:
        db.add_url(url)
        flash('URL adicionada com sucesso', 'success')
    else:
        flash('URL inválida. Deve ser um endereço .onion', 'error')
    return redirect(url_for('index'))

@app.route('/toggle_url/<int:url_id>', methods=['POST'])
def toggle_url(url_id):
    db.toggle_url_status(url_id)
    flash('Status da URL alterado com sucesso', 'success')
    return redirect(url_for('index'))

@app.route('/delete_url/<int:url_id>', methods=['POST'])
def delete_url(url_id):
    db.delete_url(url_id)
    flash('URL removida com sucesso', 'success')
    return redirect(url_for('index'))

@app.route('/toggle_crawler', methods=['POST'])
def toggle_crawler():
    global crawler_thread, crawler_running
    
    if crawler_running:
        crawler_running = False
        flash('Monitoramento parado', 'success')
    else:
        crawler_running = True
        crawler_thread = threading.Thread(target=run_crawler)
        crawler_thread.daemon = True
        crawler_thread.start()
        flash('Monitoramento iniciado', 'success')
    
    return redirect(url_for('index'))

def run_crawler():
    global crawler_running
    while crawler_running:
        active_urls = db.get_active_urls()
        keywords = db.get_all_keywords()
        
        for url in active_urls:
            if not crawler_running:
                break
            try:
                results = crawler.crawl_url(url['url'], [k['keyword'] for k in keywords])
                for result in results:
                    db.add_result(result)
            except Exception as e:
                print(f"Error crawling {url}: {e}")
        
        # Espera 5 minutos entre varreduras
        for _ in range(300):
            if not crawler_running:
                break
            time.sleep(1)

@app.route('/export_results')
def export_results():
    results = db.get_all_results()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'URL', 'Keyword', 'Context', 'Timestamp'])
    
    for result in results:
        writer.writerow([
            result['id'],
            result['url'],
            result['keyword'],
            result['context'],
            result['timestamp']
        ])
    
    output.seek(0)
    
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype='text/csv',
        as_attachment=True,
        download_name='darkweb_monitor_results.csv'
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
