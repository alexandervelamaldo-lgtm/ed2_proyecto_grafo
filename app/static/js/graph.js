/* =========================================================================
   graph.js · Render del grafo con vis-network (compartido por index/resultado)
   ========================================================================= */
let network = null;
let allNodes = null;
let allEdges = null;

// Paleta de colores por tipo de ciudad (coincide con la leyenda del HTML)
const COLORES_TIPO = {
    capital:    { background: '#6366f1', border: '#4f46e5' },
    normal:     { background: '#0ea5e9', border: '#0284c7' },
    turistica:  { background: '#10b981', border: '#059669' },
    comercial:  { background: '#f59e0b', border: '#d97706' },
    industrial: { background: '#8b5cf6', border: '#7c3aed' },
};
const COLOR_ARISTA = '#475569';
const COLOR_RUTA = '#fb7185';
const COLOR_RUTA_BORDE = '#f43f5e';

function colorPorTipo(tipo) {
    return COLORES_TIPO[tipo] || COLORES_TIPO.normal;
}

function cargarGrafo() {
    fetch('/api/data')
        .then(res => res.json())
        .then(data => {
            const nodes = new vis.DataSet(
                (data.nodes || []).map(n => ({
                    id: n.id,
                    label: n.label,
                    title: `${n.label} · ${n.tipo}`,
                    color: colorPorTipo(n.tipo),
                    tipo: n.tipo,
                }))
            );

            const edgesSet = new vis.DataSet(
                (data.edges || []).map(e => ({
                    id: e.id,
                    from: e.from,
                    to: e.to,
                    label: `${e.distancia} km\n${e.tiempo} min\n${e.peaje} Bs`,
                    title: `Distancia: ${e.distancia} km · Tiempo: ${e.tiempo} min · Peaje: ${e.peaje} Bs`,
                    color: { color: COLOR_ARISTA, opacity: 0.7 },
                    width: 2,
                }))
            );

            allNodes = nodes;
            allEdges = edgesSet;

            const container = document.getElementById('mynetwork');
            const options = {
                nodes: {
                    shape: 'dot',
                    size: 22,
                    borderWidth: 2,
                    shadow: { enabled: true, color: 'rgba(0,0,0,0.45)', size: 10, x: 0, y: 4 },
                    font: { size: 16, color: '#e6edf7', face: 'Inter', strokeWidth: 4, strokeColor: 'rgba(2,6,23,0.9)' },
                },
                edges: {
                    width: 2,
                    smooth: { type: 'continuous', roundness: 0.45 },
                    color: { color: COLOR_ARISTA, opacity: 0.7 },
                    font: { color: '#cbd5e1', size: 11, face: 'Inter', multi: false,
                            background: 'rgba(10,16,32,0.82)', strokeWidth: 0, vadjust: 0 },
                },
                physics: {
                    enabled: true,
                    stabilization: { iterations: 130 },
                    barnesHut: { gravitationalConstant: -8200, springConstant: 0.04, springLength: 120 },
                },
                interaction: { dragNodes: true, dragView: true, zoomView: true, hover: true, tooltipDelay: 180 },
            };

            network = new vis.Network(container, { nodes, edges: edgesSet }, options);

            // Al estabilizar el layout, congelar la física: evita el bucle de
            // animación continuo (menos CPU) y deja el grafo quieto.
            network.once('stabilizationIterationsDone', function () {
                network.setOptions({ physics: false });
                if (typeof rutaCamino !== 'undefined' && rutaCamino && rutaCamino.length > 0) {
                    resaltarRuta(rutaCamino);
                }
            });

            // Resaltado inmediato por si la estabilización ya había terminado
            if (typeof rutaCamino !== 'undefined' && rutaCamino && rutaCamino.length > 0) {
                resaltarRuta(rutaCamino);
            }

            network.on('doubleClick', function (params) {
                if (params.nodes.length > 0) mostrarInfoCiudad(params.nodes[0]);
            });
        })
        .catch(error => console.error('Error cargando grafo:', error));
}

function resaltarRuta(camino) {
    if (!allEdges || !allNodes || !network || !camino || camino.length === 0) return;

    allEdges.update(allEdges.map(edge => ({
        id: edge.id,
        color: { color: COLOR_ARISTA, opacity: 0.4 },
        width: 2,
    })));

    const aResaltar = [];
    for (let i = 0; i < camino.length - 1; i++) {
        const id1 = `${camino[i]}-${camino[i + 1]}`;
        const id2 = `${camino[i + 1]}-${camino[i]}`;
        const id = allEdges.get(id1) ? id1 : (allEdges.get(id2) ? id2 : null);
        if (id) aResaltar.push({ id, color: { color: COLOR_RUTA, opacity: 1 }, width: 5 });
    }
    if (aResaltar.length > 0) allEdges.update(aResaltar);

    allNodes.update(allNodes.map(node => {
        const enRuta = camino.includes(node.id);
        return {
            id: node.id,
            color: enRuta ? { background: COLOR_RUTA, border: COLOR_RUTA_BORDE } : colorPorTipo(node.tipo),
            size: enRuta ? 30 : 22,
            borderWidth: enRuta ? 4 : 2,
        };
    }));
}

function mostrarInfoCiudad(ciudad) {
    fetch(`/api/ciudad/${encodeURIComponent(ciudad)}`)
        .then(res => res.json())
        .then(data => {
            if (data.error) return;
            // Si la página define un modal de info (index), úsalo; si no, alerta.
            if (typeof window.mostrarCiudadEnModal === 'function') {
                window.mostrarCiudadEnModal(data);
                return;
            }
            let msg = `${data.nombre} (${data.tipo})\nConexiones: ${data.conexiones}\n\n`;
            (data.rutas || []).forEach(r => {
                msg += `• ${r.destino} — ${r.distancia} km, ${r.tiempo} min, ${r.peaje} Bs\n`;
            });
            alert(msg);
        })
        .catch(error => console.error('Error obteniendo info de ciudad:', error));
}

document.addEventListener('DOMContentLoaded', cargarGrafo);
