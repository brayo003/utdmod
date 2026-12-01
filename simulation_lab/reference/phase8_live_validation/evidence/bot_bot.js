// UTD Phase 8 headless test controller.
// Real Minecraft protocol client (mineflayer). Performs genuine player block-break
// and movement actions against the disposable dedicated server.
const mineflayer = require('mineflayer');
const pathfinder = require('mineflayer-pathfinder');

const HOST = process.env.MC_HOST || '127.0.0.1';
const PORT = parseInt(process.env.MC_PORT || '25595', 10);
const USER = process.env.MC_USER || 'UTDProbe';

function log(event, data = {}) {
  process.stdout.write(JSON.stringify({ t: new Date().toISOString(), event, ...data }) + '\n');
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function dist(a, b) {
  return Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2);
}

async function main() {
  const mode = process.argv[2] || 'probe';
  const bot = mineflayer.createBot({ host: HOST, port: PORT, username: USER, auth: 'offline', version: '1.20.4' });
  bot.loadPlugin(pathfinder.pathfinder);

  bot.on('kicked', r => log('kicked', { reason: String(r) }));
  bot.on('error', e => log('error', { message: String(e && e.stack || e) }));
  bot.on('end', r => { log('end', { reason: String(r) }); });

  await new Promise((resolve, reject) => {
    const to = setTimeout(() => reject(new Error('spawn timeout')), 60000);
    bot.once('spawn', () => { clearTimeout(to); resolve(); });
  });
  log('spawn', { pos: bot.entity.position, username: bot.username });

  // Ensure operator/admin actions are possible for this test controller.
  const wantMode = (mode === 'walkline' || mode === 'pace') ? 'survival' : 'creative';
  try { bot.chat(`/gamemode ${wantMode}`); } catch (e) { log('warn', { msg: 'gamemode chat failed' }); }
  await sleep(1200);

  const tp = async (x, y, z) => {
    bot.chat(`/tp ${USER} ${x} ${y} ${z}`);
    await sleep(600);
    log('teleport', { requested: { x, y, z }, actual: bot.entity.position });
  };

  if (mode === 'probe') {
    log('probe', {
      pos: bot.entity.position,
      blockBelow: bot.blockAt(bot.entity.position.offset(0, -1, 0))?.name,
      game: bot.game,
    });
  }

  if (mode === 'minebox') {
    // minebox x1 y1 z1 x2 y2 z2 [max]
    const [x1, y1, z1, x2, y2, z2, maxArg] = process.argv.slice(3).map(Number);
    const max = maxArg || 400;
    const targets = [];
    for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
      for (let y = Math.max(y1, y2); y >= Math.min(y1, y2); y--)
        for (let z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) {
          const b = bot.blockAt(new (require('vec3').Vec3)(x, y, z));
          if (b && b.name !== 'air' && b.name !== 'cave_air' && b.name !== 'void_air') {
            targets.push({ x, y, z, name: b.name });
          }
        }
    log('minebox.plan', { blocks: targets.length, max });
    let mined = 0, skipped = 0;
    for (const t of targets) {
      if (mined >= max) break;
      const p = new (require('vec3').Vec3)(t.x, t.y, t.z);
      const cur = bot.blockAt(p);
      if (!cur || cur.name === 'air') { skipped++; continue; }
      // If out of reach, teleport directly above the target block.
      const eye = bot.entity.position.offset(0, 1.62, 0);
      if (dist(eye, p.offset(0.5, 0.5, 0.5)) > 4.3) {
        await tp(t.x + 0.5, t.y + 1.2, t.z + 0.5);
        await sleep(250);
      }
      try {
        await bot.dig(cur, true);
        mined++;
        log('mined', { pos: t, block: t.name, n: mined });
      } catch (e) {
        log('dig.fail', { pos: t, error: String(e.message || e) });
        skipped++;
      }
      if (mined % 25 === 0) log('progress', { mined, pos: bot.entity.position });
    }
    log('minebox.done', { mined, skipped, pos: bot.entity.position, time: bot.time.timeOfDay });
  }

  if (mode === 'diglist') {
    // diglist "x,y,z;x,y,z;..."
    const spec = process.argv[3] || '';
    const pts = spec.split(';').filter(Boolean).map(s => s.split(',').map(Number));
    log('diglist.plan', { count: pts.length });
    let mined = 0;
    for (const [x, y, z] of pts) {
      const p = new (require('vec3').Vec3)(x, y, z);
      let cur = bot.blockAt(p);
      const eye = bot.entity.position.offset(0, 1.62, 0);
      if (!cur || cur.name === 'air' || dist(eye, p.offset(0.5, 0.5, 0.5)) > 4.3) {
        await tp(x + 0.5, y + 1.2, z + 0.5);
        await sleep(500);
        cur = bot.blockAt(p);
      }
      if (!cur || cur.name === 'air') { log('diglist.skip', { pos: { x, y, z }, block: cur ? cur.name : null }); continue; }
      try { await bot.dig(cur, true); mined++; log('mined', { pos: { x, y, z }, block: cur.name, n: mined }); }
      catch (e) { log('dig.fail', { pos: { x, y, z }, error: String(e.message || e) }); }
    }
    log('diglist.done', { mined });
  }

  if (mode === 'walk') {
    // walk x z [timeoutMs]
    const [tx, tz, timeoutArg] = process.argv.slice(3).map(Number);
    const md = require('minecraft-data')(bot.version).mineflayer ? null : null;
    const { Movements } = require('mineflayer-pathfinder');
    const moves = new Movements(bot);
    moves.canDig = false;
    moves.allow1by1towers = false;
    moves.scafoldingBlocks = [];
    bot.pathfinder.setMovements(moves);
    log('walk.start', { target: { x: tx, z: tz }, from: bot.entity.position });
    const goal = new pathfinder.goals.GoalXZ(tx, tz);
    const started = Date.now();
    try {
      await Promise.race([
        bot.pathfinder.goto(goal),
        sleep(timeoutArg || 90000).then(() => { throw new Error('walk timeout'); }),
      ]);
      log('walk.done', { pos: bot.entity.position, ms: Date.now() - started });
    } catch (e) {
      log('walk.fail', { pos: bot.entity.position, error: String(e.message || e), ms: Date.now() - started });
    }
  }

  if (mode === 'hold') {
    const secs = Number(process.argv[3] || 60);
    const until = Date.now() + secs * 1000;
    log('hold.start', { secs, pos: bot.entity.position });
    while (Date.now() < until) {
      await sleep(10000);
      log('hold.tick', { pos: bot.entity.position, health: bot.health, food: bot.food });
    }
    log('hold.done', { pos: bot.entity.position });
  }

  if (mode === 'walkline') {
    // walkline dirX dirZ seconds [sprint] [x y z]
    const argv = process.argv.slice(3);
    const [dirX, dirZ, secs, sprintFlag, tx, ty, tz] = argv;
    if (tx !== undefined && tx !== '') {
      bot.chat(`/tp ${USER} ${Number(tx)} ${Number(ty)} ${Number(tz)}`);
      await sleep(800);
      log('walkline.tp', { pos: bot.entity.position });
    }
    const sx = Number(dirX), sz = Number(dirZ), sec = Number(secs);
    const yaw = Math.atan2(-sx, sz);
    await bot.look(yaw, 0, true);
    const from = bot.entity.position.clone();
    log('walkline.start', { from, dir: { x: sx, z: sz }, sec, sprint: !!sprintFlag });
    if (sprintFlag) bot.setControlState('sprint', true);
    bot.setControlState('forward', true);
    const started = Date.now();
    while (Date.now() - started < sec * 1000) {
      await sleep(1000);
      log('walkline.tick', { pos: bot.entity.position, dist: bot.entity.position.distanceTo(from) });
    }
    bot.setControlState('forward', false);
    bot.setControlState('sprint', false);
    log('walkline.done', { pos: bot.entity.position, dist: bot.entity.position.distanceTo(from) });
  }

  if (mode === 'scan') {
    // scan x1 y1 z1 x2 y2 z2 filter
    const a = process.argv.slice(3).map((v, i) => (i < 6 ? Number(v) : v));
    const [x1, y1, z1, x2, y2, z2, filter] = a;
    const found = {};
    const list = [];
    for (let x = Math.min(x1, x2); x <= Math.max(x1, x2); x++)
      for (let y = Math.min(y1, y2); y <= Math.max(y1, y2); y++)
        for (let z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) {
          const b = bot.blockAt(new (require('vec3').Vec3)(x, y, z));
          if (!b) { found['<unloaded>'] = (found['<unloaded>'] || 0) + 1; continue; }
          found[b.name] = (found[b.name] || 0) + 1;
          if (!filter || b.name.includes(filter)) list.push({ x, y, z, name: b.name });
        }
    log('scan.done', { filter: filter || null, counts: found, matches: list });
  }

  if (mode === 'pace') {
    // pace x1 x2 z seconds [sprint]
    const [x1, x2, z, secs, sprintFlag] = process.argv.slice(3);
    const lo = Math.min(Number(x1), Number(x2)), hi = Math.max(Number(x1), Number(x2));
    const zc = Number(z), sec = Number(secs);
    bot.chat(`/tp ${USER} ${lo + 1} 96 ${zc}`);
    await sleep(800);
    let dir = 1;
    const yawPlus = Math.atan2(-1, 0), yawMinus = Math.atan2(1, 0);
    await bot.look(yawPlus, 0, true);
    if (sprintFlag) bot.setControlState('sprint', true);
    bot.setControlState('forward', true);
    const started = Date.now();
    log('pace.start', { lo, hi, z: zc, sec, sprint: !!sprintFlag, pos: bot.entity.position });
    while (Date.now() - started < sec * 1000) {
      await sleep(500);
      const p = bot.entity.position;
      if (dir > 0 && p.x >= hi) { dir = -1; await bot.look(yawMinus, 0, true); log('pace.turn', { dir, pos: p }); }
      else if (dir < 0 && p.x <= lo) { dir = 1; await bot.look(yawPlus, 0, true); log('pace.turn', { dir, pos: p }); }
      if (p.y < 90) { log('pace.fell', { pos: p }); break; }
    }
    bot.setControlState('forward', false);
    bot.setControlState('sprint', false);
    log('pace.done', { pos: bot.entity.position, ms: Date.now() - started });
  }

  if (mode === 'tp') {
    // tp x y z [waitMs]
    const [x, y, z, waitArg] = process.argv.slice(3);
    bot.chat(`/tp ${USER} ${Number(x)} ${Number(y)} ${Number(z)}`);
    await sleep(Number(waitArg || 4000));
    log('tp.done', { pos: bot.entity.position, loadedChunks: Object.keys(bot.world?.columns || {}).length });
  }

  if (mode === 'tpdig') {
    // tpdig x z count [radius] — teleport, land, then break nearby natural blocks
    const [x, z, countArg, radiusArg] = process.argv.slice(3);
    const count = Number(countArg || 20);
    const radius = Number(radiusArg || 4);
    bot.chat(`/tp ${USER} ${Number(x)} 200 ${Number(z)}`);
    const landStart = Date.now();
    while (Date.now() - landStart < 20000) {
      await sleep(500);
      if (bot.entity.onGround) break;
    }
    await sleep(1500);
    const base = bot.entity.position;
    log('tpdig.landed', { pos: base, onGround: bot.entity.onGround });
    const cands = [];
    for (let dy = 1; dy >= -8; dy--)
      for (let dx = -radius; dx <= radius; dx++)
        for (let dz = -radius; dz <= radius; dz++) {
          const bx = Math.floor(base.x) + dx, by = Math.floor(base.y) + dy, bz = Math.floor(base.z) + dz;
          const b = bot.blockAt(new (require('vec3').Vec3)(bx, by, bz));
          if (b && !['air', 'cave_air', 'void_air', 'water', 'lava', 'bedrock'].includes(b.name)) {
            cands.push({ x: bx, y: by, z: bz, name: b.name });
          }
        }
    log('tpdig.plan', { candidates: cands.length, count });
    let mined = 0;
    for (const t of cands) {
      if (mined >= count) break;
      const p = new (require('vec3').Vec3)(t.x, t.y, t.z);
      const cur = bot.blockAt(p);
      if (!cur || cur.name === 'air') continue;
      try { await bot.dig(cur, true); mined++; log('mined', { pos: { x: t.x, y: t.y, z: t.z }, block: cur.name, n: mined }); }
      catch (e) { log('dig.fail', { pos: { x: t.x, y: t.y, z: t.z }, error: String(e.message || e) }); }
    }
    log('tpdig.done', { mined, pos: bot.entity.position });
    const holdArg = process.argv.slice(3)[4];
    if (holdArg) {
      const until = Date.now() + Number(holdArg) * 1000;
      log('tpdig.hold.start', { secs: Number(holdArg) });
      while (Date.now() < until) { await sleep(5000); log('tpdig.hold.tick', { pos: bot.entity.position }); }
      log('tpdig.hold.done', {});
    }
  }

  if (mode === 'jump') {
    for (let i = 0; i < 5; i++) { bot.setControlState('jump', true); await sleep(300); bot.setControlState('jump', false); await sleep(300); }
    log('jump.done', { pos: bot.entity.position });
  }

  await sleep(500);
  bot.quit('phase8-done');
  await sleep(500);
  process.exit(0);
}

main().catch(e => { log('fatal', { error: String(e && e.stack || e) }); process.exit(1); });
