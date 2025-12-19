const ctx = document.getElementById('marketChart').getContext('2d');
let myChart;

// Colors for dataset
const colors = [
    'rgba(255, 99, 132, 1)',
    'rgba(54, 162, 235, 1)',
    'rgba(255, 206, 86, 1)',
    'rgba(75, 192, 192, 1)',
    'rgba(153, 102, 255, 1)',
    'rgba(255, 159, 64, 1)'
];

function initChart() {
    myChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: [],
            datasets: []
        },
        options: {
            responsive: true,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            scales: {
                y: {
                    title: { display: true, text: 'Normalized Value (Base 100)' }
                }
            }
        }
    });
}

async function addSymbol(symbol) {
    if (myChart.data.datasets.some(ds => ds.label === symbol)) {
        alert("Já adicionado!");
        return;
    }

    const btn = document.getElementById('addBtn');

    try {
        btn.classList.add('btn-loading');

        const res = await fetch(`/dashboard/api/prices?symbol=${symbol}`);
        if (!res.ok) throw new Error("Erro ao buscar dados");
        
        const data = await res.json();
        if (data.length === 0) {
            alert("Sem dados para " + symbol);
            return;
        }

        // If it's the first dataset, set labels
        const labels = data.map(d => d.date);
        
        // We might need to align dates if comparing diff ranges ideally,
        // but for simplicity we assume recent year and we just use the first one's labels
        // or just update labels if this one is longer? ChartJS handles unique labels if distinct?
        // Let's simplified: Set labels from the first added series.
        if (myChart.data.datasets.length === 0) {
            myChart.data.labels = labels;
        }

        const color = colors[myChart.data.datasets.length % colors.length];

        myChart.data.datasets.push({
            label: symbol,
            data: data.map(d => d.value),
            borderColor: color,
            backgroundColor: color,
            borderWidth: 2,
            tension: 0.1
            // pointRadius: 0
        });
        
        myChart.update();
        renderActiveSymbols();

    } catch (e) {
        console.error(e);
        alert("Falha ao carregar " + symbol);
    } finally {
        btn.classList.remove('btn-loading');
    }
}

function removeSymbol(symbolLabel) {
    const datasets = myChart.data.datasets;
    const index = datasets.findIndex(ds => ds.label === symbolLabel);
    
    if (index !== -1) {
        datasets.splice(index, 1);
        myChart.update();
        renderActiveSymbols();
    }
}

function renderActiveSymbols() {
    const container = document.getElementById('activeSymbols');
    container.innerHTML = '';
    
    myChart.data.datasets.forEach(ds => {
        const div = document.createElement('div');
        div.className = 'symbol-tag';
        
        // Color dot from dataset
        const dot = document.createElement('span');
        dot.style.backgroundColor = ds.borderColor; // using border color since we used it for logic
        
        const text = document.createTextNode(ds.label);
        
        const btn = document.createElement('button');
        btn.className = 'btn-remove-symbol';
        btn.innerHTML = '&times;';
        btn.onclick = () => removeSymbol(ds.label);
        
        div.appendChild(dot);
        div.appendChild(text);
        div.appendChild(btn);
        
        container.appendChild(div);
    });
}

document.getElementById('addBtn').addEventListener('click', () => {
    const sym = document.getElementById('symbolSelect').value;
    if (sym) addSymbol(sym);
});

document.getElementById('clearBtn').addEventListener('click', () => {
    myChart.data.datasets = [];
    myChart.data.labels = [];
    myChart.update();
    renderActiveSymbols();
});

initChart();
