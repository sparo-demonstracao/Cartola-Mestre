document.addEventListener('DOMContentLoaded', () => {

    /* ── Refs ── */
    const btnBuscar = document.getElementById('btn-buscar');
    const btnRelatorio = document.getElementById('btn-relatorio');
    const tabBtnRelatorio = document.getElementById('tab-btn-relatorio');
    const loadingOverlay = document.getElementById('loading');
    const loadingText = document.getElementById('loading-text');
    const pitchPlayers = document.getElementById('pitch-players');
    const tableBody = document.getElementById('players-table-body');
    const inflGrid = document.getElementById('influenciadores-grid');
    const rodadaBadge = document.getElementById('rodada-badge');
    const mercadoStatusLabel = document.getElementById('mercado-status-label');
    const consensoTitle = document.getElementById('consenso-title');
    const relatorioContent = document.getElementById('relatorio-content');
    const relatorioLoading = document.getElementById('relatorio-loading');
    const btnAuth = document.getElementById('btn-auth');
    const btnAuthText = document.getElementById('btn-auth-text');

    /* ── Estado Global ── */
    const appState = { notebook_id: null, rodada: null, consensus: null };

    /* ── Autodetecção de Rodada ── */
    appState.rodadaFetch = 1;

    async function initRodadaAtual() {
        try {
            const res = await fetch('/api/status-mercado');
            if (res.ok) {
                const status = await res.json();
                appState.rodadaFetch = status.rodada_alvo;
                
                rodadaBadge.textContent = `Rodada ${status.rodada_alvo}`;
                if (status.status_mercado === 1) {
                    rodadaBadge.style.borderColor = 'var(--primary)';
                    rodadaBadge.style.color = '#FFF';
                    mercadoStatusLabel.textContent = 'MERCADO ABERTO';
                    mercadoStatusLabel.style.color = 'var(--primary)';
                } else if (status.status_mercado === 2) {
                    rodadaBadge.style.borderColor = '#FFC107'; 
                    rodadaBadge.style.color = '#FFF';
                    mercadoStatusLabel.textContent = 'JOGOS ROLANDO';
                    mercadoStatusLabel.style.color = '#FFC107';
                } else {
                    rodadaBadge.style.borderColor = '#FFC107';
                    rodadaBadge.style.color = '#FFF';
                    mercadoStatusLabel.textContent = 'MERCADO FECHADO';
                    mercadoStatusLabel.style.color = '#FFC107';
                }
            } else {
                rodadaBadge.textContent = `Rodada 1 (Falha API)`;
            }
        } catch(e) {
            rodadaBadge.textContent = 'Rodada 1 (Offline)';
        }
    }
    
    initRodadaAtual();

    /* ── Tabs ── */
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
        });
    });

    /* ── Posições no campo (4-3-3, top/left %) ── */
    const positions = {
        goleiro: [{ top: 88, left: 50 }],
        zagueiros: [{ top: 73, left: 33 }, { top: 73, left: 67 }],
        laterais: [{ top: 64, left: 13 }, { top: 64, left: 87 }],
        meias: [{ top: 46, left: 23 }, { top: 50, left: 50 }, { top: 46, left: 77 }],
        atacantes: [{ top: 27, left: 23 }, { top: 22, left: 50 }, { top: 27, left: 77 }]
    };

    /* ── Btn Autenticar Click ── */
    if (btnAuth) {
        btnAuth.addEventListener('click', async () => {
            btnAuth.disabled = true;
            btnAuthText.textContent = 'Aguardando Login...';
            btnAuth.style.opacity = '0.7';

            try {
                const res = await fetch('/api/auth/renovar', { method: 'POST' });
                if (!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || `Erro ${res.status}`);
                }
                btnAuthText.textContent = '✅ IA Conectada';
                btnAuth.style.color = '#00C853';
                btnAuth.style.borderColor = '#00C853';
                
                setTimeout(() => {
                    btnAuthText.textContent = 'RENOVAR LOGIN';
                    btnAuth.style.color = '';
                    btnAuth.style.borderColor = '';
                }, 4000);
            } catch (err) {
                alert(`Falha ao tentar renovar a sessão: ${err.message}`);
                btnAuthText.textContent = 'RENOVAR LOGIN';
            } finally {
                btnAuth.disabled = false;
                btnAuth.style.opacity = '1';
            }
        });
    }

    /* ── Btn Buscar Click ── */
    btnBuscar.addEventListener('click', async () => {
        const rodada = appState.rodadaFetch || 1;
        btnBuscar.disabled = true;
        loadingOverlay.style.display = 'flex';
        loadingText.innerText = `🔍 Buscando vídeos da Rodada ${rodada}...`;

        // Atualiza títulos imediatamente
        if (consensoTitle) consensoTitle.textContent = `O CONSENSO DA RODADA ${rodada}`;

        const steps = [
            [5000, `🎬 Filtrando vídeos sobre a Rodada ${rodada}...`],
            [14000, '🤖 Conectando ao NotebookLM...'],
            [28000, '💬 Perguntando à Inteligência Artificial...'],
            [55000, '📊 Computando Matemática do Consenso...'],
            [80000, '⏳ Quase lá, finalizando análise...']
        ];
        const timers = steps.map(([ms, msg]) => setTimeout(() => loadingText.innerText = msg, ms));

        try {
            const response = await fetch('/api/escalacao/gerar', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ rodada })
            });
            if (!response.ok) {
                const errData = await response.json().catch(() => ({}));
                throw new Error(errData.detail || `Servidor retornou ${response.status}`);
            }
            const data = await response.json();

            // Limpa e parseia a string JSON
            let rawJson = data.texto_consenso || '';
            if (rawJson.includes('{')) {
                rawJson = rawJson.substring(rawJson.indexOf('{'), rawJson.lastIndexOf('}') + 1);
            }

            const parsed = JSON.parse(rawJson);
            const totalCanais = (data.videos_analisados || []).length || 1;

            // Salva estado para o relatório
            appState.notebook_id = data.notebook_id;
            appState.rodada = data.rodada || rodada;
            appState.consensus = parsed.consensus || parsed;

            // Mostra botão e aba de relatório
            if (btnRelatorio) btnRelatorio.style.display = 'flex';
            if (tabBtnRelatorio) tabBtnRelatorio.style.display = 'block';

            // Atualiza título do consenso com a rodada respondida pela API
            const rodadaRetornada = data.rodada || rodada;
            if (consensoTitle) consensoTitle.textContent = `O CONSENSO DA RODADA ${rodadaRetornada}`;

            // Renderiza os dois painéis
            renderConsenso(parsed.consensus || parsed, totalCanais);
            renderInfluenciadores(parsed.escalacoes_individuais || [], data.videos_analisados || []);


        } catch (err) {
            alert(`Erro: ${err.message}`);
            console.error(err);
        } finally {
            timers.forEach(t => clearTimeout(t));
            loadingOverlay.style.display = 'none';
            btnBuscar.disabled = false;
            btnBuscar.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor"><path d="M12 22C17.5228 22 22 17.5228 22 12C22 6.47715 17.5228 2 12 2C6.47715 2 2 6.47715 2 12C2 17.5228 6.47715 22 12 22Z" stroke-width="2"/><path d="M12 6V12L16 14" stroke-width="2" stroke-linecap="round"/></svg> ATUALIZAR CONSENSO`;
        }
    });

    /* ── Btn Gerar Relatório Click ── */
    if (btnRelatorio) {
        btnRelatorio.addEventListener('click', async () => {
            if (!appState.notebook_id) {
                alert('Gere uma escalação primeiro!');
                return;
            }

            // Navega para aba do relatório
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
            if (tabBtnRelatorio) tabBtnRelatorio.classList.add('active');
            const tabRelatorio = document.getElementById('tab-relatorio');
            if (tabRelatorio) tabRelatorio.classList.add('active');

            btnRelatorio.disabled = true;
            if (relatorioLoading) relatorioLoading.style.display = 'flex';
            if (relatorioContent) relatorioContent.style.display = 'none';

            try {
                const res = await fetch('/api/relatorio/gerar', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        notebook_id: appState.notebook_id,
                        rodada: appState.rodada,
                        consensus: appState.consensus
                    })
                });
                if (!res.ok) {
                    const errData = await res.json().catch(() => ({}));
                    throw new Error(errData.detail || `Erro ${res.status}`);
                }
                const data = await res.json();
                renderRelatorio(data.relatorio, appState.rodada);
                if (data.slide_deck_url) renderSlideDeck(data.slide_deck_url);
            } catch (err) {
                if (relatorioContent) {
                    relatorioContent.innerHTML = `<div class="relatorio-empty" style="color:#ff5252">⚠️ Erro ao gerar relatório: ${err.message}</div>`;
                    relatorioContent.style.display = 'block';
                }
            } finally {
                if (relatorioLoading) relatorioLoading.style.display = 'none';
                if (relatorioContent) relatorioContent.style.display = 'block';
                btnRelatorio.disabled = false;
            }
        });
    }

    /* ── Renderiza Consenso ── */
    function renderConsenso(data, totalCanais) {
        pitchPlayers.innerHTML = '';
        tableBody.innerHTML = '';

        const grupos = [
            { key: 'tecnico', pos: 'TEC', label: 'Técnico', inField: false },
            { key: 'goleiro', pos: 'GOL', label: 'Goleiro', inField: true, posKey: 'goleiro' },
            { key: 'laterais', pos: 'LAT', label: 'Lateral', inField: true, posKey: 'laterais' },
            { key: 'zagueiros', pos: 'ZAG', label: 'Zagueiro', inField: true, posKey: 'zagueiros' },
            { key: 'meias', pos: 'MEI', label: 'Meia', inField: true, posKey: 'meias' },
            { key: 'atacantes', pos: 'ATA', label: 'Atacante', inField: true, posKey: 'atacantes' },
        ];

        grupos.forEach(({ key, pos, inField, posKey }) => {
            const raw = data[key];
            if (!raw) return;
            const players = Array.isArray(raw) ? raw : [raw];
            players.forEach((p, i) => {
                if (inField && positions[posKey] && positions[posKey][i]) {
                    criarNodeCampo(p, positions[posKey][i], totalCanais);
                }
                adicionarLinhaTabela(p, pos, totalCanais);
            });
        });

        // Banco de Reservas
        if (data.banco && data.banco.length > 0) {
            const trDiv = document.createElement('tr');
            trDiv.className = 'banco-divider-row';
            trDiv.innerHTML = `<td colspan="4">RESERVAS RECOMENDADOS</td>`;
            tableBody.appendChild(trDiv);

            data.banco.forEach(p => {
                adicionarLinhaTabela(p, p.pos || 'BAN', totalCanais);
            });
        }
    }

    /* ── Node no Campo ── */
    function criarNodeCampo(player, coord, totalCanais) {
        const div = document.createElement('div');
        div.className = 'player-node';
        div.style.top = `${coord.top}%`;
        div.style.left = `${coord.left}%`;

        const capHtml = player.capitao ? `<div class="capitao-badge">C</div>` : '';
        const timeAbv = (player.time_abreviado || player.time || player.clube || player.equipe || '???').substring(0, 3).toUpperCase();

        // Pega Nome e Sobrenome (máx 2 palavras) ou o nome inteiro se for curto
        const partesNome = (player.nome || 'Jogador').split(' ');
        const nomeCurto = partesNome.length > 1 ? `${partesNome[0]} ${partesNome[partesNome.length - 1]}` : partesNome[0];

        const votos = player.votos || '-';
        const influHtml = (player.influenciadores || []).join('<br>') || 'N/D';

        const TEAM_COLORS = {
            'PAL': 'linear-gradient(135deg, #006437, #001f11)',
            'FLU': 'linear-gradient(135deg, #8b0000 33%, #006039 33% 66%, #fff 66%)',
            'FLA': 'linear-gradient(135deg, #c22a1e 50%, #111 50%)',
            'BOT': 'linear-gradient(135deg, #111 50%, #fff 50%)',
            'VAS': 'linear-gradient(135deg, #111 50%, #fff 50%)',
            'COR': 'linear-gradient(135deg, #fff 50%, #111 50%)',
            'SAO': 'linear-gradient(135deg, #fe0000 33%, #fff 33% 66%, #111 66%)',
            'SAN': 'linear-gradient(135deg, #fff 50%, #111 50%)',
            'CAM': 'linear-gradient(135deg, #111 50%, #fff 50%)',
            'CRU': 'linear-gradient(135deg, #003a94, #001538)',
            'GRE': 'linear-gradient(135deg, #0d83c6 33%, #111 33% 66%, #fff 66%)',
            'INT': 'linear-gradient(135deg, #e30613, #6b0005)',
            'BAH': 'linear-gradient(135deg, #00529b 33%, #fff 33% 66%, #cc0000 66%)',
            'VIT': 'linear-gradient(135deg, #cc0000 50%, #111 50%)',
            'FOR': 'linear-gradient(135deg, #00275e 33%, #fff 33% 66%, #c8102e 66%)',
            'CEA': 'linear-gradient(135deg, #111 50%, #fff 50%)',
            'CAP': 'linear-gradient(135deg, #c8102e 50%, #111 50%)',
            'CFC': 'linear-gradient(135deg, #005c2b 50%, #fff 50%)',
            'RBB': 'linear-gradient(135deg, #c8102e 33%, #fce000 33% 66%, #fff 66%)',
            'BGT': 'linear-gradient(135deg, #c8102e 33%, #fce000 33% 66%, #fff 66%)',
            'BRG': 'linear-gradient(135deg, #c8102e 33%, #fce000 33% 66%, #fff 66%)',
            'JUV': 'linear-gradient(135deg, #005c2b 50%, #fff 50%)',
            'CRI': 'linear-gradient(135deg, #fce000 33%, #111 33% 66%, #fff 66%)',
            'GOI': 'linear-gradient(135deg, #006039, #002213)',
            'ACG': 'linear-gradient(135deg, #c8102e 50%, #111 50%)',
            'CUI': 'linear-gradient(135deg, #005c2b 50%, #fce000 50%)',
            'BRA': 'linear-gradient(135deg, #c8102e 33%, #fce000 33% 66%, #fff 66%)' // Bragantino / Brasil
        };
        const bgCor = TEAM_COLORS[timeAbv] || 'var(--bg-panel)';
        const textShadow = TEAM_COLORS[timeAbv] ? 'text-shadow: 1px 1px 2px rgba(0,0,0,0.8); color: #fff;' : '';

        div.innerHTML = `
            <div class="player-shirt" style="background: ${bgCor}; ${textShadow}">
                ${timeAbv}
                ${capHtml}
            </div>
            <div class="player-card">
                <div class="p-name">${nomeCurto}</div>
                <div class="p-votes">▲ ${votos} voto${votos !== 1 ? 's' : ''}</div>
            </div>
            <div class="player-tooltip">
                <strong>${player.nome || 'Jogador'}</strong>
                <p>🏟️ ${timeAbv} &nbsp;|&nbsp; 💰 ${player.preco || '--'}</p>
                <p>👥 <b>${votos}/${totalCanais}</b> canais:<br>${influHtml}</p>
            </div>
        `;
        pitchPlayers.appendChild(div);
    }

    /* ── Linha na Tabela ── */
    function adicionarLinhaTabela(p, pos, totalCanais) {
        const tr = document.createElement('tr');
        const votos = p.votos ?? '-';
        const barPct = totalCanais > 0 && typeof votos === 'number' ? Math.round((votos / totalCanais) * 100) : 0;
        const influNames = (p.influenciadores || []).join(', ') || 'N/D';
        const capHtml = p.capitao ? `<span class="cap-tag">C</span>` : '';

        tr.innerHTML = `
            <td class="td-pos">${pos}</td>
            <td class="td-name">
                <div class="td-name-inner">
                    ${capHtml}
                    ${p.nome || '?'}
                    <span class="td-team">${(p.time_abreviado || p.time || p.clube || p.equipe || '').substring(0, 3).toUpperCase()}</span>
                </div>
                <div class="influencers-names">${influNames}</div>
            </td>
            <td>
                <div class="vote-bar-wrap">
                    <div class="vote-bar" style="width: ${barPct}px; max-width: 60px;"></div>
                    <span class="vote-count">${votos}</span>
                </div>
            </td>
            <td class="td-price right">${p.preco || '--'}</td>
        `;
        tableBody.appendChild(tr);
    }

    /* ── Renderiza Influenciadores ── */
    function renderInfluenciadores(escalacoes, videosAnalisados) {
        inflGrid.innerHTML = '';
        if (!escalacoes || escalacoes.length === 0) {
            inflGrid.innerHTML = `<div class="empty-msg">Dados individuais por influenciador não disponíveis nesta resposta da IA.<br><br>
            <strong>Vídeos analisados:</strong><br>${videosAnalisados.map(v => `<a href="${v.url}" target="_blank" style="color:#7C4DFF">${v.title}</a>`).join('<br>')}</div>`;
            return;
        }

        escalacoes.forEach(esc => {
            let videoUrl = esc.video_url || '#';
            let videoTitulo = esc.video_titulo || 'Ver vídeo';
            if (videoUrl === '#' || !videoUrl.includes('youtube')) {
                const match = videosAnalisados.find(v => v.title.toLowerCase().includes((esc.canal || '').toLowerCase().slice(0, 8)));
                if (match) { videoUrl = match.url; videoTitulo = match.title; }
            }

            const card = document.createElement('div');
            card.className = 'infl-card';

            let bancoHtml = '';
            if (esc.banco && esc.banco.length > 0) {
                bancoHtml = `
                    <div class="infl-banco-divider">Banco de Reservas</div>
                    ${esc.banco.map(j => `
                        <div class="infl-player-row banco-row">
                            <span style="width:8px"></span>
                            <span class="infl-pos">${j.pos}</span>
                            <span class="infl-name">${j.nome}</span>
                            <span class="infl-team">${j.time || j.time_abreviado || ''}</span>
                        </div>
                    `).join('')}
                `;
            }

            card.innerHTML = `
                <div class="infl-card-header">
                    <span class="infl-canal">📺 ${esc.canal || 'Canal'}</span>
                    <span class="infl-video-title" title="${videoTitulo}">🎬 ${videoTitulo}</span>
                    <a class="infl-video-link" href="${videoUrl}" target="_blank">🔗 Abrir no YouTube ↗</a>
                </div>
                <div class="infl-divider"></div>
                <div class="infl-players">
                    ${(esc.jogadores || []).map(j => `
                        <div class="infl-player-row">
                            ${j.capitao ? `<span class="cap-dot" title="Capitão"></span>` : '<span style="width:8px"></span>'}
                            <span class="infl-pos">${j.pos}</span>
                            <span class="infl-name">${j.nome}</span>
                            <span class="infl-team">${j.time || j.time_abreviado || ''}</span>
                        </div>
                    `).join('')}
                    ${bancoHtml}
                </div>
            `;
            inflGrid.appendChild(card);
        });
    }

    /* ── Renderiza Slide Deck ── */
    function renderSlideDeck(url) {
        const section = document.getElementById('slide-deck-section');
        const downloadLink = document.getElementById('slide-deck-download');
        const preview = document.getElementById('slide-deck-preview');
        if (!section) return;

        const isPdf = url.endsWith('.pdf');

        if (downloadLink) {
            downloadLink.href = url;
            downloadLink.textContent = isPdf ? 'Download PDF' : 'Download PowerPoint';
        }

        if (preview) {
            if (isPdf) {
                preview.innerHTML = `<iframe src="${url}" class="slide-pdf-viewer" frameborder="0"></iframe>`;
            } else {
                // Embutir slides de powerpoint direto via visualizador do google
                const viewerUrl = `https://docs.google.com/viewer?url=${encodeURIComponent(url)}&embedded=true`;
                preview.innerHTML = `<iframe src="${viewerUrl}" class="slide-pdf-viewer" frameborder="0" style="width: 100%; height: 500px;"></iframe>`;
            }
        }

        section.style.display = 'block';
    }

    /* ── Renderiza Relatório ── */
    function renderRelatorio(markdownText, rodada) {
        const html = parseMarkdown(markdownText);
        relatorioContent.innerHTML = `
            <div class="relatorio-header">
                <h2>📋 Análise Completa da Rodada ${rodada}</h2>
                <span class="relatorio-badge">NotebookLM AI</span>
            </div>
            <div class="relatorio-body">${html}</div>
        `;
    }

    /* ── Confrontos ── */
    const confrontosGrid = document.getElementById('confrontos-grid');
    const confrontosTitle = document.getElementById('confrontos-title');
    const btnConfrontos = document.getElementById('btn-confrontos');

    btnConfrontos.addEventListener('click', loadConfrontos);

    document.getElementById('tab-btn-confrontos').addEventListener('click', () => {
        if (confrontosGrid.querySelector('.empty-msg')) loadConfrontos();
    });

    async function loadConfrontos() {
        const rodada = appState.rodadaFetch || 1;
        confrontosTitle.textContent = `CONFRONTOS DA RODADA ${rodada}`;
        confrontosGrid.innerHTML = '<div style="display:flex;flex-direction:column;align-items:center;padding:40px;gap:12px;color:#888"><div class="loader"></div><p>Buscando odds...</p></div>';
        btnConfrontos.disabled = true;

        try {
            const r = await fetch(`/api/confrontos?rodada=${rodada}`);
            if (!r.ok) throw new Error(`Erro ${r.status}`);
            const data = await r.json();
            renderConfrontos(data.partidas, rodada);
        } catch (e) {
            confrontosGrid.innerHTML = `<div class="empty-msg">Erro ao buscar confrontos: ${e.message}</div>`;
        } finally {
            btnConfrontos.disabled = false;
        }
    }

    function renderConfrontos(partidas, rodada) {
        if (!partidas || partidas.length === 0) {
            confrontosGrid.innerHTML = '<div class="empty-msg">Nenhum confronto encontrado.<br><small style="color:#444">Os jogos desta rodada podem ainda não estar disponíveis.</small></div>';
            return;
        }

        confrontosGrid.innerHTML = '';

        partidas.forEach(p => {
            const h = p.prob_home, d = p.prob_draw, a = p.prob_away;
            const hasProbs = h !== null && h !== undefined;
            const winHome = hasProbs && h >= a && h >= d;
            const winAway = hasProbs && a > h && a >= d;

            let dateStr = '';
            if (p.commence_time) {
                const dt = new Date(p.commence_time);
                dateStr = dt.toLocaleDateString('pt-BR', { weekday: 'short', day: '2-digit', month: '2-digit' }) +
                    ' · ' + dt.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
            }

            const probsHtml = hasProbs ? `
                <div class="match-probs">
                    <div class="prob-block">
                        <span class="prob-label">${p.home_abrev}</span>
                        <span class="prob-value ${winHome ? 'prob-winner' : 'prob-loser'}">${h}%</span>
                        <div class="prob-bar-track"><div class="prob-bar-fill" style="width:${h}%;background:${winHome ? 'var(--primary)' : 'rgba(255,255,255,0.15)'}"></div></div>
                    </div>
                    <div class="prob-block">
                        <span class="prob-label">EMP</span>
                        <span class="prob-value prob-draw">${d}%</span>
                        <div class="prob-bar-track"><div class="prob-bar-fill" style="width:${d}%;background:#FFC107"></div></div>
                    </div>
                    <div class="prob-block">
                        <span class="prob-label">${p.away_abrev}</span>
                        <span class="prob-value ${winAway ? 'prob-winner' : 'prob-loser'}">${a}%</span>
                        <div class="prob-bar-track"><div class="prob-bar-fill" style="width:${a}%;background:${winAway ? 'var(--primary)' : 'rgba(255,255,255,0.15)'}"></div></div>
                    </div>
                </div>
                <div style="text-align:center">
                    ${winHome ? `<span class="fav-badge">⭐ ${p.home} favorito</span>`
                        : winAway ? `<span class="fav-badge">⭐ ${p.away} favorito</span>`
                        : `<span class="fav-badge fav-eq">⚖️ Equilíbrado</span>`}
                </div>` : '<div style="text-align:center;font-size:0.75rem;color:#555;padding:8px">Odds ainda não disponíveis</div>';

            const card = document.createElement('div');
            card.className = 'match-card';
            card.innerHTML = `
                ${dateStr ? `<div class="match-date">🗓️ ${dateStr}</div>` : ''}
                <div class="match-teams">
                    <div class="match-team-block">
                        <span class="match-team-name">${p.home}</span>
                        <span class="match-team-abrev">${p.home_abrev}</span>
                    </div>
                    <span class="match-vs">VS</span>
                    <div class="match-team-block match-team-right">
                        <span class="match-team-name">${p.away}</span>
                        <span class="match-team-abrev">${p.away_abrev}</span>
                    </div>
                </div>
                ${probsHtml}
            `;
            confrontosGrid.appendChild(card);
        });
    }

    /* ── Parser Markdown Simples ── */
    function parseMarkdown(text) {
        return text
            .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
            .replace(/^### (.+)$/gm, '<h3 class="md-h3">$1</h3>')
            .replace(/^## (.+)$/gm, '<h2 class="md-h2">$1</h2>')
            .replace(/^# (.+)$/gm, '<h1 class="md-h1">$1</h1>')
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.+?)\*/g, '<em>$1</em>')
            .replace(/^---$/gm, '<hr class="md-hr">')
            .replace(/^- (.+)$/gm, '<li>$1</li>')
            .replace(/(<li>[\s\S]*?<\/li>\n?)+/g, '<ul class="md-ul">$&</ul>')
            .replace(/\n\n/g, '</p><p class="md-p">')
            .replace(/\n/g, '<br>');
    }
});
