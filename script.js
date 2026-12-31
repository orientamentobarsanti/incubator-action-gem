const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');

const scoreEl = document.getElementById('score');
const livesEl = document.getElementById('lives');

let score = 0;
let lives = 3;

const keys = {
    right: false,
    left: false,
    up: false
};

window.addEventListener('keydown', (e) => {
    if (e.code === 'ArrowRight' || e.code === 'KeyD') keys.right = true;
    if (e.code === 'ArrowLeft' || e.code === 'KeyA') keys.left = true;
    if (e.code === 'ArrowUp' || e.code === 'Space' || e.code === 'KeyW') {
        if (!player.jumping) {
            player.vy = player.jumpStrength;
            player.jumping = true;
        }
    }
});

window.addEventListener('keyup', (e) => {
    if (e.code === 'ArrowRight' || e.code === 'KeyD') keys.right = false;
    if (e.code === 'ArrowLeft' || e.code === 'KeyA') keys.left = false;
});

const player = {
    x: 50,
    y: 200,
    width: 30,
    height: 40,
    speed: 4,
    vy: 0,
    gravity: 0.5,
    jumpStrength: -11,
    jumping: false,
    color: '#e52521'
};

const platforms = [
    { x: 0, y: 360, width: 800, height: 40, color: '#00a800' },
    { x: 300, y: 260, width: 150, height: 20, color: '#c84c0c' },
    { x: 550, y: 180, width: 150, height: 20, color: '#c84c0c' },
    { x: 100, y: 180, width: 120, height: 20, color: '#c84c0c' }
];

const coins = [
    { x: 350, y: 220, width: 20, height: 20, collected: false },
    { x: 600, y: 140, width: 20, height: 20, collected: false },
    { x: 150, y: 140, width: 20, height: 20, collected: false },
    { x: 400, y: 320, width: 20, height: 20, collected: false }
];

const enemies = [
    { x: 320, y: 330, width: 30, height: 30, vx: 1, minX: 300, maxX: 430, color: '#8b4513' },
    { x: 580, y: 150, width: 30, height: 30, vx: -1, minX: 550, maxX: 670, color: '#8b4513' }
];

function resetPlayer() {
    player.x = 50;
    player.y = 200;
    player.vy = 0;
    player.jumping = false;
}

function update() {
    // Movimento orizzontale
    if (keys.right) player.x += player.speed;
    if (keys.left) player.x -= player.speed;

    // Bordi canvas
    if (player.x < 0) player.x = 0;
    if (player.x + player.width > canvas.width) player.x = canvas.width - player.width;

    // Gravità
    player.vy += player.gravity;
    player.y += player.vy;

    // Collisione con piattaforme
    player.jumping = true;
    for (let p of platforms) {
        if (
            player.x < p.x + p.width &&
            player.x + player.width > p.x &&
            player.y + player.height > p.y &&
            player.y + player.height - player.vy <= p.y
        ) {
            player.y = p.y - player.height;
            player.vy = 0;
            player.jumping = false;
        }
    }

    // Raccolta monete
    for (let c of coins) {
        if (!c.collected &&
            player.x < c.x + c.width &&
            player.x + player.width > c.x &&
            player.y < c.y + c.height &&
            player.y + player.height > c.y
        ) {
            c.collected = true;
            score += 100;
            scoreEl.textContent = score;
        }
    }

    // Movimento e collisione nemici
    for (let e of enemies) {
        e.x += e.vx;
        if (e.x < e.minX || e.x + e.width > e.maxX) {
            e.vx *= -1;
        }

        // Controllo collisione player-nemico
        if (
            player.x < e.x + e.width &&
            player.x + player.width > e.x &&
            player.y < e.y + e.height &&
            player.y + player.height > e.y
        ) {
            // Salto in testa al nemico
            if (player.vy > 0 && player.y + player.height - player.vy <= e.y + 10) {
                e.y = 1000; // Rimuove temporaneamente il nemico
                player.vy = -8;
                score += 200;
                scoreEl.textContent = score;
            } else {
                lives--;
                livesEl.textContent = lives;
                resetPlayer();
                if (lives <= 0) {
                    alert('Game Over! Punteggio finale: ' + score);
                    document.location.reload();
                }
            }
        }
    }

    // Caduta nel vuoto
    if (player.y > canvas.height) {
        lives--;
        livesEl.textContent = lives;
        resetPlayer();
        if (lives <= 0) {
            alert('Game Over! Punteggio finale: ' + score);
            document.location.reload();
        }
    }
}

function draw() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // Disegna piattaforme
    for (let p of platforms) {
        ctx.fillStyle = p.color;
        ctx.fillRect(p.x, p.y, p.width, p.height);
    }

    // Disegna monete
    for (let c of coins) {
        if (!c.collected) {
            ctx.fillStyle = '#f1c40f';
            ctx.beginPath();
            ctx.arc(c.x + c.width/2, c.y + c.height/2, c.width/2, 0, Math.PI * 2);
            ctx.fill();
            ctx.closePath();
        }
    }

    // Disegna nemici
    for (let e of enemies) {
        ctx.fillStyle = e.color;
        ctx.fillRect(e.x, e.y, e.width, e.height);
        // Occhi del nemico
        ctx.fillStyle = '#fff';
        ctx.fillRect(e.x + 5, e.y + 5, 6, 6);
        ctx.fillRect(e.x + 18, e.y + 5, 6, 6);
    }

    // Disegna giocatore (Mario style)
    ctx.fillStyle = player.color;
    ctx.fillRect(player.x, player.y, player.width, player.height);
    // Cappello / dettagli
    ctx.fillStyle = '#b51814';
    ctx.fillRect(player.x + 5, player.y, 20, 10);
}

function loop() {
    update();
    draw();
    requestAnimationFrame(loop);
}

loop();