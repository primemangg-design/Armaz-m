import { world, system, ItemStack } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";

// Port não oficial de Overgrown Vegetation (mod original: yayuy)
const NS = "ovbu";
const MAX_FOCI = 40, MAX_RADIUS = 40, MOB_CAPS = [4, 8, 14];
// todas as colunas do círculo, do centro para fora (sem deixar buracos)
const DISK = [];
for (let x = -MAX_RADIUS; x <= MAX_RADIUS; x++) for (let z = -MAX_RADIUS; z <= MAX_RADIUS; z++) {
  const d = Math.hypot(x, z);
  if (d <= MAX_RADIUS) DISK.push([x, z, d]);
}
DISK.sort((a, b) => a[2] - b[2]);
// velocidade em colunas por segundo: lenta (padrão), normal, rápida
const SPEEDS = { 1: 6, 2: 16, 3: 40 };
let speed = 1;
const SOFT = new Set(["minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:large_fern",
  "minecraft:dandelion", "minecraft:poppy", "minecraft:deadbush", "minecraft:snow_layer",
  "minecraft:blue_orchid", "minecraft:allium", "minecraft:azure_bluet", "minecraft:red_tulip", "minecraft:orange_tulip", "minecraft:white_tulip", "minecraft:pink_tulip", "minecraft:oxeye_daisy", "minecraft:cornflower", "minecraft:lily_of_the_valley", "minecraft:sunflower", "minecraft:lilac", "minecraft:rose_bush", "minecraft:peony", "minecraft:brown_mushroom", "minecraft:red_mushroom", "minecraft:oak_sapling", "minecraft:spruce_sapling", "minecraft:birch_sapling", "minecraft:jungle_sapling", "minecraft:acacia_sapling", "minecraft:dark_oak_sapling", "minecraft:sweet_berry_bush", "minecraft:pink_petals", "minecraft:wildflowers", "minecraft:leaf_litter", "minecraft:bush", "minecraft:firefly_bush", "minecraft:short_dry_grass", "minecraft:tall_dry_grass", "minecraft:vine"]);
let foci = [];
let natural = true;

const rnd = (n) => Math.floor(Math.random() * n);
const pick = (a) => a[rnd(a.length)];
const save = () => world.setDynamicProperty(NS + ":state", JSON.stringify({ foci, off: !natural, speed, disk: 1 }));
function load() {
  const raw = world.getDynamicProperty(NS + ":state");
  if (typeof raw !== "string") return;
  try { const s = JSON.parse(raw); foci = (s.foci ?? []).map((f) => (s.disk ? f : { ...f, i: 0, r: 1 })); natural = !s.off; speed = SPEEDS[s.speed] ? s.speed : 1; } catch { foci = []; }
}

function addFocus(dim, loc) {
  if (foci.length >= MAX_FOCI) {
    // libera o lugar de um foco que já terminou
    const done = foci.findIndex((f) => f.done);
    if (done < 0) return false;
    foci.splice(done, 1);
  }
  if (foci.some((f) => f.d === dim.id && Math.hypot(f.x - loc.x, f.z - loc.z) < 16)) return false;
  foci.push({ d: dim.id, x: Math.floor(loc.x), y: Math.floor(loc.y), z: Math.floor(loc.z), r: 1, i: 0 });
  save();
  return true;
}

function blockAt(dim, x, y, z) {
  try { return dim.getBlock({ x, y, z }); } catch { return undefined; }
}

// marca as folhas em volta como permanentes, para não apodrecerem e soltarem mudas/gravetos/maçãs
const shielded = new Set();
function shield(dim, x, y, z) {
  if (shielded.size > 20000) shielded.clear();
  for (let dx = -4; dx <= 4; dx++) for (let dz = -4; dz <= 4; dz++) {
    const key = `${dim.id}|${x + dx}|${z + dz}|${y >> 4}`;
    if (shielded.has(key)) continue;
    let loaded = true;
    for (let yy = y + 6; yy >= y - 10; yy--) {
      const b = blockAt(dim, x + dx, yy, z + dz);
      if (!b) { loaded = false; break; }
      if (b.typeId.startsWith("minecraft:") && b.typeId.includes("leaves")) {
        try { b.setPermutation(b.permutation.withState("persistent_bit", true)); } catch {}
      }
    }
    if (loaded) shielded.add(key);
  }
}

// itens soltos por plantas no instante em que o chão muda são apagados (só os itens de planta)
const changed = new Map();
const JUNK = /sapling|^minecraft:(stick|apple|wheat_seeds|short_grass|tall_grass|fern|large_fern|dandelion|poppy|blue_orchid|allium|azure_bluet|oxeye_daisy|cornflower|lily_of_the_valley|sunflower|lilac|rose_bush|peony|brown_mushroom|red_mushroom|sugar_cane|cactus|sweet_berries|cocoa_beans|vine|deadbush|bamboo|pink_petals|wildflowers|leaf_litter|bush|firefly_bush)$|_tulip$/;
const cell = (dim, x, z) => `${dim.id}|${x >> 2}|${z >> 2}`;
world.afterEvents.entitySpawn.subscribe((ev) => {
  const e = ev.entity;
  if (!e?.isValid || e.typeId !== "minecraft:item") return;
  const when = changed.get(cell(e.dimension, Math.floor(e.location.x), Math.floor(e.location.z)));
  if (when === undefined || system.currentTick - when > 40) return;
  const id = e.getComponent("minecraft:item")?.itemStack.typeId;
  if (id && JUNK.test(id)) e.remove();
});

const GENERIC = /stone|andesite|diorite|granite|tuff|calcite|terracotta|hardened_clay|concrete$|basalt|deepslate|planks|bricks|_wood$|_hyphae$|_stem$|stripped_|_ore$|_log$|clay|gravel|sand|dirt|mud|moss_block|wool$|nylium|_block$|cobble|prismarine|purpur|quartz|^minecraft:snow$|bookshelf|pumpkin$|melon/;
const KEEP = /stairs|slab|wall|fence|door|button|pressure|sign|rail|pane|carpet|sapling|torch|anvil|bed|table|cutter|furnace|dispenser|hopper|piston|command|spawner|skull|head|banner|candle|chain|bars|lantern|campfire|shulker|chest|barrel|coral|pot$|bud|cluster|roots$|mushroom$|propagule|powder|frame|redstone_block|grindstone|glowstone|lodestone|netherite|diamond_block|emerald_block|gold_block|iron_block|beacon|respawn|reinforced|structure|jigsaw|barrier|border|bulb|grate|ladder|lever|cane|bamboo|cactus|azalea$|sponge|slime|honey/;
function coverOf(id) {
  if (CFG.map[id]) return CFG.map[id];
  if (!id.startsWith("minecraft:") || KEEP.test(id) || !GENERIC.test(id.slice(10))) return undefined;
  return NS + (/_(log|wood|stem|hyphae)$/.test(id) ? ":overgrown_log" : ":overgrown_block");
}
// área protegida por uma Estaca Ley com energia
let wards = [];
const warded = (dim, x, z) => wards.some((w) => w.d === dim.id && Math.hypot(x - w.x, z - w.z) <= 12);
function infect(dim, x, y, z) {
  const b = blockAt(dim, x, y, z);
  if (!b) return false;
  const to = coverOf(b.typeId);
  if (!to || warded(dim, x, z)) return false;
  if (/_(log|leaves|leaves_flowered)$/.test(b.typeId)) shield(dim, x, y, z);
  changed.set(cell(dim, x, z), system.currentTick);
  if (changed.size > 4000) changed.clear();
  // tira primeiro a planta de cima, para ela não virar item
  const above = blockAt(dim, x, y + 1, z);
  if (above && SOFT.has(above.typeId)) {
    const top = blockAt(dim, x, y + 2, z);
    if (top && SOFT.has(top.typeId)) try { top.setType("minecraft:air"); } catch {}
    try { above.setType("minecraft:air"); } catch {}
  }
  try { b.setType(to); taken++; } catch { return false; }
  if (Math.random() < 0.12 && !to.includes("leaves")) {
    const up = blockAt(dim, x, y + 1, z);
    if (up && up.isAir) try { up.setType(pick(CFG.plants)); } catch {}
  }
  return true;
}

// trata uma coluna: do topo para baixo, troca o que der e coloca plantas
function column(dim, f, x, z) {
  // começa bem acima: copas altas ou em morro também são alcançadas
  let start = f.y + 32;
  if (dim.id === "minecraft:overworld") {
    try {
      const top = dim.getTopmostBlock({ x, z });
      if (top && top.location.y - f.y < 48 && f.y - top.location.y < 40) start = Math.max(top.location.y + 1, f.y + 24);
    } catch {}
  }
  // desce a coluna inteira: pega o topo e tudo que está exposto (paredes, buracos e cavernas)
  const bottom = Math.min(f.y, start) - 24;
  let ground = 0;
  for (let y = start; y >= bottom; y--) {
    const b = blockAt(dim, x, y, z);
    if (!b || b.isAir) continue;
    if (SOFT.has(b.typeId)) {
      try { b.setType(Math.random() < 0.35 ? pick(CFG.plants) : "minecraft:air"); } catch {}
      continue;
    }
    const id = b.typeId;
    if (!coverOf(id) || (ground >= 3 && !exposed(dim, x, y, z))) continue;
    if (infect(dim, x, y, z) && !id.includes("leaves") && !id.endsWith("_log")) ground++;
  }
}

const SIDES = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
function exposed(dim, x, y, z) {
  return SIDES.some(([a, b, c]) => {
    const n = blockAt(dim, x + a, y + b, z + c);
    return n && (n.isAir || SOFT.has(n.typeId) || n.typeId === "minecraft:water");
  });
}

// perto do jogador, continua procurando o que ficou para trás (blocos cavados, paredes, tetos)
function sweep() {
  for (const p of world.getAllPlayers()) {
    const l = p.location, dim = p.dimension;
    const near = foci.filter((f) => f.d === dim.id && Math.hypot(l.x - f.x, l.z - f.z) < f.r + 14);
    if (!near.length) continue;
    for (let n = 0; n < 60 * speed; n++) {
      const x = Math.floor(l.x) + rnd(25) - 12, y = Math.floor(l.y) + rnd(16) - 9, z = Math.floor(l.z) + rnd(25) - 12;
      const b = blockAt(dim, x, y, z);
      if (!b || !coverOf(b.typeId) || !near.some((f) => Math.hypot(x - f.x, z - f.z) <= f.r)) continue;
      if (exposed(dim, x, y, z)) infect(dim, x, y, z);
    }
  }
}
system.runInterval(sweep, 4);

function spread(f, budget) {
  const dim = world.getDimension(f.d);
  while (budget > 0 && !f.done) {
    const [ox, oz, d] = DISK[f.i];
    const x = f.x + ox, z = f.z + oz;
    if (blockAt(dim, x, f.y, z)) { column(dim, f, x, z); f.wait = 0; }
    else if ((f.wait = (f.wait ?? 0) + 1) < 30) return; // chunk descarregado: espera um pouco antes de pular
    budget--;
    f.r = Math.max(1, Math.ceil(d));
    if (++f.i >= DISK.length) finish(dim, f);
  }
}

// foco cheio: manda esporos para fora e cria focos novos, tomando o mapa
function finish(dim, f) {
  f.done = true;
  const base = Math.random() * Math.PI * 2;
  for (let k = 0; k < 2; k++) {
    const a = base + k * Math.PI * (0.6 + Math.random() * 0.8);
    const loc = { x: f.x + Math.cos(a) * MAX_RADIUS * 1.5, y: f.y, z: f.z + Math.sin(a) * MAX_RADIUS * 1.5 };
    try {
      const top = dim.id === "minecraft:overworld" ? dim.getTopmostBlock({ x: Math.floor(loc.x), z: Math.floor(loc.z) }) : undefined;
      if (top) loc.y = top.location.y;
    } catch {}
    addFocus(dim, loc);
  }
}

function naturalFocus(player, dist) {
  const dim = player.dimension;
  if (dim.id !== "minecraft:overworld") return false;
  for (let t = 0; t < 8; t++) {
    const a = Math.random() * Math.PI * 2;
    const x = Math.floor(player.location.x + Math.cos(a) * dist), z = Math.floor(player.location.z + Math.sin(a) * dist);
    try {
      const top = dim.getTopmostBlock({ x, z });
      if (top && !top.typeId.endsWith("water") && addFocus(dim, top.location)) {
        world.sendMessage(msg("§2", tr("spreading")));
        return true;
      }
    } catch {}
  }
  return false;
}

function mobsNear(dim, loc, range) {
  return dim.getEntities({ location: loc, maxDistance: range, families: [NS] });
}

function spawnNear(player, f) {
  const dim = player.dimension;
  if (mobsNear(dim, player.location, 48).length >= MOB_CAPS[opt.mobs]) return;
  const a = Math.random() * Math.PI * 2, d = 10 + rnd(14);
  const x = Math.floor(player.location.x + Math.cos(a) * d), z = Math.floor(player.location.z + Math.sin(a) * d);
  if (Math.hypot(x - f.x, z - f.z) > f.r + 4) return;
  const py = Math.floor(player.location.y);
  for (let y = py + 8; y >= py - 8; y--) {
    const ground = blockAt(dim, x, y - 1, z), body = blockAt(dim, x, y, z), head = blockAt(dim, x, y + 1, z);
    if (!ground || !body || !head) return;
    if (ground.typeId.startsWith(NS + ":") && body.isAir && head.isAir) {
      const list = phase() >= 2 ? CFG.spawnEarly.concat(CFG.spawnLate) : CFG.spawnEarly;
      try { dim.spawnEntity(pick(list), { x: x + 0.5, y, z: z + 0.5 }); } catch {}
      return;
    }
  }
}

// ---------- infecção por esporos ----------
function protectedHead(entity) {
  try {
    const head = entity.getComponent("minecraft:equippable")?.getEquipment("Head");
    return head?.typeId === NS + ":protective_mask" ? 0.9 : head?.typeId === NS + ":mouth_cloth" ? 0.5 : 0;
  } catch { return 0; }
}
function infectPlayer(player, chance) {
  if (Math.random() > chance * (1 - protectedHead(player))) return;
  if ((player.getDynamicProperty(NS + ":sick") ?? 0) > 0) return;
  player.setDynamicProperty(NS + ":sick", 180);
  player.sendMessage(msg("§2", tr("infected")));
}
function sickTick(player) {
  const left = player.getDynamicProperty(NS + ":sick") ?? 0;
  if (left <= 0) return;
  player.setDynamicProperty(NS + ":sick", left - 1);
  player.onScreenDisplay.setActionBar(msg("§2", tr("sick", left)));
  if (left % 20 === 0) {
    player.addEffect("slowness", 100, { amplifier: 0, showParticles: false });
    player.addEffect("hunger", 100, { amplifier: 0, showParticles: false });
    const hp = player.getComponent("minecraft:health");
    if (hp && hp.currentValue > 4) player.applyDamage(2);
  }
  if (left % 45 === 0) player.addEffect("nausea", 120, { showParticles: false });
}

// ---------- ciclo principal (leve, 1 vez por segundo) ----------
let second = 0;
function tick() {
  second++;
  const players = world.getAllPlayers();
  if (!players.length) return;
  if (second % 4 === 0) infectHosts(players);
  if (opt.attacks && second % 2 === 0) attacks(players);
  if (opt.quakes && phase() >= 2 && second % 420 === 0) quake(players);
  for (const p of players) {
    sickTick(p);
    const f = foci.find((o) => o.d === p.dimension.id && Math.hypot(p.location.x - o.x, p.location.z - o.z) <= o.r);
    if (!f) continue;
    if (second % 8 === 0) spawnNear(p, f);
    if (second % 3 === 0) {
      for (let i = 0; i < 6; i++) {
        try {
          p.dimension.spawnParticle("minecraft:basic_smoke_particle", {
            x: p.location.x + rnd(13) - 6, y: p.location.y + rnd(3), z: p.location.z + rnd(13) - 6 });
        } catch {}
      }
    }
    if (second % 25 === 0 && CFG.sounds.length) p.playSound(pick(CFG.sounds), { volume: 0.7 });
    if (second % 10 === 0) infectPlayer(p, 0.12);
  }
  // evolução: um hospedeiro por vez muda de estágio
  if (second % 90 === 0 && foci.length) {
    const p = pick(players);
    const list = mobsNear(p.dimension, p.location, 48).filter((e) => CFG.stage[e.typeId]);
    if (list.length) evolve(pick(list), CFG.stage);
  }
  // focos naturais: o primeiro após 30 s; depois, um novo a cada 4 min se não houver nenhum ativo por perto
  if (natural) {
    const p = pick(players);
    const active = foci.some((f) => !f.done && f.d === p.dimension.id && Math.hypot(p.location.x - f.x, p.location.z - f.z) < 128);
    if (!foci.length) { if (second >= 30 && second % 10 === 0) naturalFocus(p, 20); }
    else if (second % 240 === 0 && !active) naturalFocus(p, 48);
  }
  if (second % 20 === 0) { save(); saveSys(); }
}

let carry = 0, turn = 0;
function creep() {
  const players = world.getAllPlayers();
  const near = foci.filter((f) => !f.done && players.some((p) => p.dimension.id === f.d && Math.hypot(p.location.x - f.x, p.location.z - f.z) < 96));
  if (!near.length) return;
  carry += SPEEDS[speed] / 5; // roda 5 vezes por segundo
  const budget = Math.floor(carry);
  if (budget < 1) return;
  carry -= budget;
  spread(near[turn++ % near.length], budget);
}

function evolve(entity, table) {
  const to = table[entity.typeId];
  if (!to) return false;
  const dim = entity.dimension, loc = entity.location;
  try {
    dim.spawnEntity(to, loc);
    entity.remove();
    dim.playSound(NS + ".entity.g1.evolve_burst", loc);
    return true;
  } catch { return false; }
}

world.afterEvents.worldLoad.subscribe(() => {
  load();
  loadSys();
  system.runInterval(tick, 20);
  system.runInterval(creep, 4);
});

world.afterEvents.entityHurt.subscribe((ev) => {
  const victim = ev.hurtEntity, attacker = ev.damageSource.damagingEntity;
  if (!attacker?.isValid || !victim.isValid) return;
  if (!attacker.typeId.startsWith(NS + ":")) return;
  if (victim.typeId === "minecraft:player") infectPlayer(victim, 0.3);
  else if (CFG.hosts[victim.typeId] && Math.random() < 0.35) {
    system.run(() => { if (victim.isValid) evolve(victim, CFG.hosts); });
  }
});

world.afterEvents.entityDie.subscribe((ev) => {
  const e = ev.deadEntity;
  if (e.typeId === "minecraft:player") e.setDynamicProperty(NS + ":sick", 0);
});

world.afterEvents.itemCompleteUse.subscribe((ev) => {
  const id = ev.itemStack.typeId, p = ev.source;
  if (id === NS + ":cure_draught") {
    p.setDynamicProperty(NS + ":sick", 0);
    for (const ef of ["slowness", "hunger", "nausea"]) p.removeEffect(ef);
    p.sendMessage(msg("§a", tr("cured")));
  }
  if (id === NS + ":overgrown_rotten_flesh" || id === NS + ":overgrown_spider_eye") infectPlayer(p, 0.6);
});

// usar um Spore no chão planta um foco; o Wither Draught mata o foco
const cooldown = new Map();
world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
  const id = ev.beforeItemStack?.typeId;
  if (id !== NS + ":spore" && id !== NS + ":wither_draught") return;
  const p = ev.player;
  if (system.currentTick - (cooldown.get(p.id) ?? -100) < 20) return;
  cooldown.set(p.id, system.currentTick);
  const loc = ev.block.location;
  if (id === NS + ":wither_draught" && !rs().done.includes("t2_wither")) {
    p.sendMessage(msg("§c", { translate: "ovbu.ui.requires", with: { rawtext: [tr("research"), ] } }, ": ", { translate: "item.ovbu:wither_draught" }));
    return;
  }
  if (id === NS + ":spore") {
    if (addFocus(p.dimension, loc)) {
      p.sendMessage(msg("§2", tr("spreading")));
      consume(p, id);
    } else p.sendMessage(msg("§7", tr("busy")));
  } else {
    const before = foci.length;
    foci = foci.filter((f) => !(f.d === p.dimension.id && Math.hypot(f.x - loc.x, f.z - loc.z) <= f.r));
    if (foci.length < before) { save(); consume(p, id); p.sendMessage(msg("§a", tr("dried"))); }
  }
});

function consume(player, id) {
  if (player.getGameMode() === "Creative") return;
  const inv = player.getComponent("minecraft:inventory").container;
  const slot = player.selectedSlotIndex, it = inv.getItem(slot);
  if (!it || it.typeId !== id) return;
  if (it.amount > 1) { it.amount--; inv.setItem(slot, it); } else inv.setItem(slot, undefined);
}

// comandos: /scriptevent ovbu:start | stop | natural_on | natural_off | status
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (!ev.id.startsWith(NS + ":")) return;
  const p = ev.sourceEntity;
  const say = (m) => (p?.typeId === "minecraft:player" ? p.sendMessage(m) : world.sendMessage(m));
  const cmd = ev.id.slice(NS.length + 1);
  if (cmd === "menu" && p?.typeId === "minecraft:player") return openSoon(p);
  if (cmd === "start" && p) say(msg(addFocus(p.dimension, { x: p.location.x, y: p.location.y - 1, z: p.location.z }) ? tr("spreading") : tr("busy")));
  else if (cmd === "stop") { foci = []; taken = 0; natural = false; save(); saveSys(); say(msg("§a", tr("stopped"))); }
  else if (cmd === "natural_on" || cmd === "natural_off") { natural = cmd === "natural_on"; save(); say(msg("§a", tr("saved"))); }
  else if (cmd === "speed") { const v = Number(ev.message); if (SPEEDS[v]) { speed = v; save(); say(msg("§a", tr("saved"))); } else say("/scriptevent ovbu:speed 1|2|3"); }
  else if (cmd === "status") say(msg("§7", tr("foci", foci.filter((f) => !f.done).length)));
}, { namespaces: [NS] });

// ================= FASES, MENUS, TERREMOTOS E ATAQUES =================
const UI = "§o§v§r"; // marca que liga o visual personalizado (ui/server_form.json)
const tr = (k, ...w) => (w.length ? { translate: "ovbu.ui." + k, with: w.map(String) } : { translate: "ovbu.ui." + k });
// junta textos, traduções e cores numa só mensagem
const msg = (...parts) => ({ rawtext: parts.map((x) => (typeof x === "string" ? { text: x } : x)) });
const PHASE_AT = [0, 1, 2500, 12000]; // blocos tomados para chegar em cada fase
let taken = 0, opt = { quakes: true, attacks: true, mobs: 1, hordes: true };
const phase = () => PHASE_AT.reduce((p, v, i) => (taken >= v ? i : p), 0);
const saveSys = () => world.setDynamicProperty(NS + ":sys", JSON.stringify({ taken, opt }));
function loadSys() {
  try { const s = JSON.parse(world.getDynamicProperty(NS + ":sys") ?? "{}"); taken = s.taken ?? 0; opt = { ...opt, ...s.opt }; } catch {}
}

function form(title, body, main) { return new ActionFormData().title(msg(UI, main ? "§o§h§r" : "", title)).body(body); }

async function menu(p) {
  const r = await form({ text: "Overgrown Vegetation" }, msg(tr("ph" + phase()), "\n§7", tr("note")), true)
    .button(tr("meter"), "textures/items/ovbu_spore_meter")
    .button(tr("bestiary"), "textures/items/ovbu_scythe_blade")
    .button(tr("guide"), "textures/items/ovbu_plant_fiber")
    .button(tr("settings"), "textures/items/ovbu_conduit_engine")
    .button(tr("credits"), "textures/items/ovbu_root_crystal")
    .show(p);
  if (r.canceled) return;
  if (r.selection === 0) return meterMenu(p);
  if (r.selection === 1) return bestiary(p);
  if (r.selection === 2) return guide(p);
  if (r.selection === 4) return credits(p);
  return settings(p);
}

async function credits(p) {
  const r = await form(tr("credits"), msg(tr("cred"), "\n\n§7github.com/yayuy-01/overgrown-vegetation")).button(tr("back")).show(p);
  if (!r.canceled) return menu(p);
}

async function meterMenu(p) {
  const near = foci.filter((f) => f.d === p.dimension.id).reduce((n, f) => Math.min(n, Math.hypot(p.location.x - f.x, p.location.z - f.z) - f.r), Infinity);
  const next = PHASE_AT[phase() + 1];
  const sick = p.getDynamicProperty(NS + ":sick") ?? 0;
  const parts = [tr("ph" + phase()), "\n\n§a", tr("taken", taken), "§r\n"];
  if (next) parts.push(tr("next", next - taken), "\n");
  parts.push(tr("foci", foci.filter((f) => !f.done).length), "\n",
    near === Infinity ? tr("nonear") : near <= 0 ? tr("inside") : tr("dist", Math.ceil(near)), "\n",
    sick > 0 ? tr("sick", sick) : tr("healthy"));
  const r = await form(tr("meter"), msg(...parts)).button(tr("back")).show(p);
  if (!r.canceled) return menu(p);
}

const mobName = (m) => ({ translate: `entity.${m.id}.name` });
async function bestiary(p) {
  const f = form(tr("bestiary"), "");
  CFG.bestiary.forEach((g) => f.button(msg(tr("g" + g.g), ` §7(${g.mobs.length})`), ["scythe_blade", "scaled_hide", "spore_sac", "hydraulic_spine", "egg_sac", "heat_sac", "silk_gland"].map((t) => "textures/items/ovbu_" + t)[g.g % 7]));
  const r = await f.button(tr("back")).show(p);
  if (r.canceled) return;
  const g = CFG.bestiary[r.selection];
  if (!g) return menu(p);
  const f2 = form(tr("g" + g.g), "");
  g.mobs.forEach((m) => f2.button(mobName(m), m.icon));
  const r2 = await f2.button(tr("back")).show(p);
  if (r2.canceled) return;
  const m = g.mobs[r2.selection];
  if (!m) return bestiary(p);
  const body = msg("§c", tr("hp", m.hp), "§r\n§6", tr("dmg", m.dmg), "§r\n",
    { translate: "ovbu.ui.special", with: { rawtext: [tr(m.special)] } });
  const r3 = await form(mobName(m), body).button(tr("back"), m.icon).show(p);
  if (!r3.canceled) return bestiary(p);
}

async function guide(p) {
  const r = await form(tr("guide"), tr("guidetext")).button(tr("back")).show(p);
  if (!r.canceled) return menu(p);
}

async function settings(p) {
  const onOff = (v) => (v ? " §a✔" : " §c✖");
  const line = (label, value) => msg(tr(label), ": §e", tr(value));
  const r = await form(tr("settings"), "")
    .button(line("speed", ["slow", "normal", "fast"][speed - 1]), "textures/items/ovbu_spore")
    .button(line("amount", ["few", "normal", "many"][opt.mobs]), "textures/items/ovbu_egg_falcimnes")
    .button(msg(tr("natural"), onOff(natural)), "textures/items/ovbu_spore")
    .button(msg(tr("quakes"), onOff(opt.quakes)), "textures/items/ovbu_spore_meter")
    .button(msg(tr("attacks"), onOff(opt.attacks)), "textures/items/ovbu_conduit_sword")
    .button(msg(tr("hordes"), onOff(opt.hordes)), "textures/items/ovbu_egg_falcimnes")
    .button(tr("back"))
    .show(p);
  if (r.canceled) return;
  if (r.selection === 6) return menu(p);
  if (r.selection === 0) speed = (speed % 3) + 1;
  else if (r.selection === 1) opt.mobs = (opt.mobs + 1) % 3;
  else if (r.selection === 2) natural = !natural;
  else if (r.selection === 3) opt.quakes = !opt.quakes;
  else if (r.selection === 4) opt.attacks = !opt.attacks;
  else opt.hordes = !opt.hordes;
  save(); saveSys();
  return settings(p);
}

const openSoon = (p) => system.run(() => menu(p).catch(() => {}));

// animais e monstros dentro da mancha são infectados
function infectHosts(players) {
  const seen = new Set();
  for (const p of players) {
    for (const e of p.dimension.getEntities({ location: p.location, maxDistance: 48 })) {
      if (seen.has(e.id) || !CFG.hosts[e.typeId] || e.nameTag) continue;
      seen.add(e.id);
      const l = e.location;
      let inside = false;
      for (let dy = 0; dy >= -2 && !inside; dy--) {
        const b = blockAt(e.dimension, Math.floor(l.x), Math.floor(l.y) + dy, Math.floor(l.z));
        inside = !!b && b.typeId.startsWith(NS + ":");
      }
      if (inside && Math.random() < 0.2) evolve(e, CFG.hosts);
    }
  }
}

function quake(players) {
  const p = pick(players);
  const f = foci.find((o) => o.d === p.dimension.id && Math.hypot(p.location.x - o.x, p.location.z - o.z) < o.r + 24);
  if (!f) return;
  p.sendMessage(msg("§e", tr("quake1")));
  try { p.runCommand("camerashake add @s 0.6 4 positional"); } catch {}
  system.runTimeout(() => {
    if (!p.isValid) return;
    p.sendMessage(msg("§2", tr("quake2")));
    const dim = p.dimension;
    const x = Math.floor(p.location.x) + 6 + rnd(6), z = Math.floor(p.location.z) + rnd(9) - 4, y0 = Math.floor(p.location.y);
    for (let y = y0 + 6; y >= y0 - 8; y--) {
      const b = blockAt(dim, x, y, z);
      if (!b || b.isAir) continue;
      for (let i = 0; i < 12; i++) try { dim.spawnParticle("minecraft:basic_smoke_particle", { x: x + Math.random() * 3, y: y + 1 + Math.random() * 2, z: z + Math.random() * 3 }); } catch {}
      addFocus(dim, { x, y, z });
      break;
    }
    if (Math.hypot(p.location.x - x, p.location.z - z) < 12) infectPlayer(p, 0.3);
  }, 80);
}

// ataques especiais (versão do Bedrock: à distância, bote e ninho gerando filhotes)
const cool = new Map();
function attacks(players) {
  const done = new Set();
  for (const p of players) {
    if (p.getGameMode() === "Creative" || p.getGameMode() === "Spectator") continue;
    for (const e of p.dimension.getEntities({ location: p.location, maxDistance: 18, families: [NS] })) {
      if (done.has(e.id)) continue;
      done.add(e.id);
      const kind = CFG.special[e.typeId];
      if (!kind || (cool.get(e.id) ?? 0) > system.currentTick) continue;
      const a = e.location, b = p.location;
      const dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, d = Math.hypot(dx, dy, dz);
      if (kind === "ranged" && d > 4) {
        cool.set(e.id, system.currentTick + 100);
        for (let i = 1; i <= 8; i++) try { e.dimension.spawnParticle("minecraft:villager_happy", { x: a.x + (dx * i) / 8, y: a.y + 1.2 + (dy * i) / 8, z: a.z + (dz * i) / 8 }); } catch {}
        const from = { ...b };
        system.runTimeout(() => {
          // dá para desviar: só acerta quem não saiu do lugar
          if (p.isValid && Math.hypot(p.location.x - from.x, p.location.z - from.z) < 1.5) { p.applyDamage(4); infectPlayer(p, 0.25); }
        }, 12);
      } else if (kind === "leap" && d > 4 && d < 12) {
        cool.set(e.id, system.currentTick + 80);
        try { e.applyImpulse({ x: (dx / d) * 0.9, y: 0.45, z: (dz / d) * 0.9 }); } catch {}
      } else if (kind === "nest" && mobsNear(e.dimension, a, 32).length < MOB_CAPS[opt.mobs]) {
        cool.set(e.id, system.currentTick + 400);
        try { e.dimension.spawnEntity(pick(CFG.spawnEarly), { x: a.x + 1, y: a.y + 0.5, z: a.z }); } catch {}
      }
    }
  }
  if (cool.size > 500) cool.clear();
}

// entrega o medidor (abre o menu) na primeira entrada
world.afterEvents.playerSpawn.subscribe((ev) => {
  const p = ev.player;
  if (p.getDynamicProperty(NS + ":kit")) return;
  p.setDynamicProperty(NS + ":kit", true);
  try { p.getComponent("minecraft:inventory").container.addItem(new ItemStack(NS + ":spore_meter", 1)); } catch {}
  p.sendMessage(msg("§2Overgrown Vegetation§r: ", tr("welcome")));
});
world.afterEvents.itemUse.subscribe((ev) => {
  if (ev.itemStack?.typeId === NS + ":spore_meter") openSoon(ev.source);
});

// como no Java: segurando o Medidor, mostra ao vivo a situação da infecção
system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    try {
      const item = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
      if (item?.typeId !== NS + ":spore_meter" || (p.getDynamicProperty(NS + ":sick") ?? 0) > 0) continue;
      const near = foci.filter((f) => f.d === p.dimension.id).reduce((n, f) => Math.min(n, Math.hypot(p.location.x - f.x, p.location.z - f.z) - f.r), Infinity);
      p.onScreenDisplay.setActionBar(msg("§a", tr("ph" + phase()), "§r  ", near === Infinity ? tr("nonear") : near <= 0 ? tr("inside") : tr("dist", Math.ceil(near))));
    } catch {}
  }
}, 20);

// Adaptação (como no Java): cada morte com o mesmo tipo de arma dá 2% de resistência à espécie, até 30%
const weaponOf = (src) => {
  if (src.cause === "projectile") return "bow";
  if (/explosion/i.test(src.cause)) return "explosion";
  if (/fire|lava/i.test(src.cause)) return "fire";
  if (src.cause === "magic") return "magic";
  const id = src.damagingEntity?.getComponent?.("minecraft:inventory")?.container?.getItem(src.damagingEntity.selectedSlotIndex)?.typeId;
  if (!id) return "unarmed";
  return ["sword", "pickaxe", "axe", "mace", "trident", "spear", "shovel", "hoe"].find((t) => id.endsWith("_" + t) || id.endsWith(":" + t)) ?? "tool";
};
const adapted = () => JSON.parse(world.getDynamicProperty(NS + ":adapt") ?? "{}");
// no Java só o grupo 3 se adapta
const ADAPTIVE = new Set(["ovbu:falcimnes", "ovbu:venamnes", "ovbu:saltimnes", "ovbu:clipeimnes", "ovbu:pilimnes", "ovbu:acumnes"]);
const isOurs = (e) => ADAPTIVE.has(e?.typeId);
world.afterEvents.entityDie.subscribe((ev) => {
  const e = ev.deadEntity;
  if (!isOurs(e) || ev.damageSource.damagingEntity?.typeId !== "minecraft:player") return;
  const data = adapted(), key = e.typeId + "|" + weaponOf(ev.damageSource);
  data[key] = Math.min(15, (data[key] ?? 0) + 1);
  world.setDynamicProperty(NS + ":adapt", JSON.stringify(data));
});
world.afterEvents.entityHurt.subscribe((ev) => {
  const e = ev.hurtEntity;
  if (!e?.isValid || !isOurs(e)) return;
  const kills = adapted()[e.typeId + "|" + weaponOf(ev.damageSource)];
  if (!kills) return;
  const hp = e.getComponent("minecraft:health");
  if (hp && hp.currentValue > 0) hp.setCurrentValue(Math.min(hp.effectiveMax, hp.currentValue + ev.damage * Math.min(0.3, kills * 0.02)));
});

// ---------- Pesquisa (árvore do mod; a energia ley ainda não existe, então só leva tempo) ----------
const blockName = (id) => ({ translate: `tile.${NS}:${id}.name` });
const itemName = (id) => ({ translate: `item.${NS}:${id}` });
const NODES = [
  { id: "bench", name: blockName("research_bench"), icon: "textures/items/ovbu_spore_meter", need: [], cost: [], ticks: 0, near: [] },
  { id: "t1_fiber", name: tr("nfiber"), icon: "textures/items/ovbu_plant_fiber", need: ["bench"], cost: [["plant_fiber", 4]], ticks: 2000, near: [] },
  { id: "t2_lens", name: blockName("research_lens"), icon: "textures/items/ovbu_dormancy_sac", need: ["t1_fiber"], cost: [["dormancy_sac", 1], ["plant_fiber", 2]], ticks: 2000, near: [] },
  { id: "t2_wither", name: itemName("wither_draught"), icon: "textures/items/ovbu_wither_draught", need: ["t2_lens"], cost: [["spore_sac", 2], ["dormancy_sac", 1]], ticks: 6000, near: ["research_lens"] },
  { id: "t2_ore", name: tr("nore"), icon: "textures/items/ovbu_raw_fungal_metal", need: ["t2_lens"], cost: [["raw_fungal_metal", 3]], ticks: 6000, near: ["research_lens"] },
  { id: "t3_resonator", name: blockName("ley_resonator"), icon: "textures/items/ovbu_fungal_metal_ingot", need: ["t2_ore"], cost: [["raw_fungal_metal", 2], ["spore_eater_mushroom", 1]], ticks: 6000, near: ["research_lens"] },
];
const rs = () => JSON.parse(world.getDynamicProperty(NS + ":research") ?? '{"done":["bench"]}');
const rsSave = (v) => world.setDynamicProperty(NS + ":research", JSON.stringify(v));
const invOf = (p) => p.getComponent("minecraft:inventory").container;
function count(p, id) {
  const c = invOf(p); let n = 0;
  for (let i = 0; i < c.size; i++) { const it = c.getItem(i); if (it?.typeId === id) n += it.amount; }
  return n;
}
function take(p, id, n) {
  const c = invOf(p);
  for (let i = 0; i < c.size && n > 0; i++) {
    const it = c.getItem(i);
    if (it?.typeId !== id) continue;
    if (it.amount > n) { it.amount -= n; c.setItem(i, it); n = 0; } else { n -= it.amount; c.setItem(i, undefined); }
  }
}
const hasNear = (dim, l, id) => {
  for (let x = -4; x <= 4; x++) for (let y = -2; y <= 2; y++) for (let z = -4; z <= 4; z++)
    if (blockAt(dim, l.x + x, l.y + y, l.z + z)?.typeId === NS + ":" + id) return true;
  return false;
};
const materialName = (id) => (id === "spore_eater_mushroom" ? blockName(id) : itemName(id));

async function research(p, bench) {
  const st = rs();
  const f = form(tr("research"), "");
  NODES.forEach((n) => {
    const mark = st.done.includes(n.id) ? "§a✔ " : st.active?.id === n.id ? `§e${Math.floor(100 - (100 * st.active.left) / n.ticks)}% ` : n.need.every((x) => st.done.includes(x)) ? "§f" : "§8";
    f.button(msg(mark, n.name), n.icon);
  });
  const r = await f.show(p);
  if (r.canceled) return;
  const n = NODES[r.selection];
  const done = st.done.includes(n.id);
  const parts = [n.name, "\n\n"];
  n.cost.forEach(([id, q]) => parts.push(count(p, NS + ":" + id) >= q ? "§a" : "§c", materialName(id), ` ${count(p, NS + ":" + id)}/${q}§r\n`));
  const req = NODES.find((x) => x.id === n.need[0]);
  if (req && !st.done.includes(req.id)) parts.push("§c", { translate: "ovbu.ui.requires", with: { rawtext: [req.name] } }, "§r\n");
  n.near.forEach((id) => parts.push("§7", { translate: "ovbu.ui.near", with: { rawtext: [blockName(id)] } }, "§r\n"));
  const gain = { t1_fiber: blockName("research_lens"), t2_lens: itemName("wither_draught"), t2_ore: blockName("ley_resonator") }[n.id];
  if (gain) parts.push("§b", { translate: "ovbu.ui.unlocks", with: { rawtext: [gain] } }, "§r\n");
  if (done) parts.push("§a", tr("rdone"));
  const f2 = form(n.name, msg(...parts));
  const can = !done && !st.active;
  if (can) f2.button(tr("start"), n.icon);
  const r2 = await f2.button(tr("back")).show(p);
  if (r2.canceled) return;
  if (can && r2.selection === 0) {
    const fail = (m) => p.sendMessage(msg("§c", m));
    if (req && !st.done.includes(req.id)) return fail({ translate: "ovbu.ui.requires", with: { rawtext: [req.name] } });
    const miss = n.near.find((id) => !hasNear(p.dimension, bench, id));
    if (miss) return fail({ translate: "ovbu.ui.near", with: { rawtext: [blockName(miss)] } });
    const now = rs();
    if (now.active || n.cost.some(([id, q]) => count(p, NS + ":" + id) < q)) return fail(tr("missing"));
    n.cost.forEach(([id, q]) => take(p, NS + ":" + id, q));
    now.active = { id: n.id, left: n.ticks, d: p.dimension.id, x: bench.x, y: bench.y, z: bench.z };
    rsSave(now);
  }
  return research(p, bench);
}

system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent(NS + ":bench", {
    onPlayerInteract: (e) => { if (e.player) { const l = e.block.location; system.run(() => research(e.player, { x: l.x, y: l.y, z: l.z })); } },
  });
});
// o estudo só anda enquanto a bancada existe e está carregada
system.runInterval(() => {
  const st = rs();
  const a = st.active;
  if (!a || blockAt(world.getDimension(a.d), a.x, a.y, a.z)?.typeId !== NS + ":research_bench") return;
  a.left -= 40;
  if (a.left <= 0) {
    st.done.push(a.id); delete st.active;
    world.sendMessage(msg("§a", { translate: "ovbu.ui.complete", with: { rawtext: [NODES.find((n) => n.id === a.id).name] } }));
  }
  rsSave(st);
}, 40);

// ---------- Hordas (versão simplificada das incursões do mod) ----------
let hordeWait = 90; // em blocos de 5 segundos
const HORDE_TAG = NS + "_horde";
function sendHorde(p, size) {
  const list = (phase() >= 3 ? CFG.spawnEarly.concat(CFG.spawnLate) : CFG.spawnEarly).filter((id) => !/nest|hylonomus|stenodictya|meganeura|arbora/.test(id));
  const dim = p.dimension, angle = Math.random() * Math.PI * 2;
  let made = 0;
  for (let i = 0; i < size * 3 && made < size; i++) {
    const dist = 22 + Math.random() * 8, a = angle + (Math.random() - 0.5) * 0.7;
    const x = Math.floor(p.location.x + Math.cos(a) * dist), z = Math.floor(p.location.z + Math.sin(a) * dist);
    try {
      const top = dim.getTopmostBlock({ x, z });
      if (!top || Math.abs(top.location.y - p.location.y) > 16) continue;
      const e = dim.spawnEntity(pick(list), { x: x + 0.5, y: top.location.y + 1, z: z + 0.5 });
      e.addTag(HORDE_TAG);
      try { e.triggerEvent(NS + ":horde"); } catch {}
      made++;
    } catch {}
  }
  if (made) p.sendMessage(msg("§c", tr("hcome")));
  return made;
}
system.runInterval(() => {
  if (!opt.hordes || phase() < 2 || --hordeWait > 0) return;
  hordeWait = 120 + rnd(120);
  const p = pick(world.getAllPlayers().filter((pl) => pl.dimension.id === "minecraft:overworld" && foci.some((f) => Math.hypot(pl.location.x - f.x, pl.location.z - f.z) < f.r + 48)));
  if (!p || p.dimension.getEntities({ tags: [HORDE_TAG], location: p.location, maxDistance: 64 }).length >= 8) return;
  if (phase() >= 3 && Math.random() < 0.3) {
    p.sendMessage(msg("§4", tr("hwarn")));
    system.runTimeout(() => { if (p.isValid) sendHorde(p, 16); }, 400);
  } else sendHorde(p, phase() >= 3 ? 10 : 6);
}, 100);

// ---------- Energia ley: a Bomba rende perto de uma linha ley e alimenta as Estacas ----------
const leyDist = (x, z) => {
  const off = (v) => Math.abs(((v % 192) + 192) % 192 - 96);
  return Math.round(Math.min(off(x + 40 * Math.sin(z / 61)), off(z + 40 * Math.sin(x / 73))));
};
const devs = () => JSON.parse(world.getDynamicProperty(NS + ":ley") ?? "[]");
const devsSave = (v) => world.setDynamicProperty(NS + ":ley", JSON.stringify(v));
const sameAt = (a, d, l) => a.d === d && a.x === l.x && a.y === l.y && a.z === l.z;
function register(block) {
  const all = devs(), l = block.location, d = block.dimension.id;
  let dev = all.find((a) => sameAt(a, d, l));
  if (!dev) { dev = { t: block.typeId, d, x: l.x, y: l.y, z: l.z, fe: 0 }; all.push(dev); devsSave(all.slice(-48)); }
  return dev;
}
world.afterEvents.playerPlaceBlock?.subscribe((ev) => {
  if (ev.block.typeId === NS + ":ley_pump" || ev.block.typeId === NS + ":ley_stake") register(ev.block);
});
system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent(NS + ":ley", {
    onPlayerInteract: (e) => {
      if (!e.player) return;
      const dev = register(e.block), p = e.player;
      if (e.block.typeId === NS + ":ley_pump")
        p.sendMessage(msg("§b", { translate: "ovbu.ui.lydist", with: [String(leyDist(dev.x, dev.z))] }, "\n§e", { translate: "ovbu.ui.lypow", with: [String(Math.floor(dev.fe))] }, "\n§7", tr("pumpinfo")));
      else p.sendMessage(msg(wards.some((w) => sameAt(w, dev.d, dev)) ? "§a" : "§c", tr(wards.some((w) => sameAt(w, dev.d, dev)) ? "stkon" : "stkoff")));
    },
  });
});
system.runInterval(() => {
  let all = devs();
  if (!all.length) { wards = []; return; }
  // tira do registro o que foi quebrado
  all = all.filter((a) => { const b = blockAt(world.getDimension(a.d), a.x, a.y, a.z); return !b || b.typeId === a.t; });
  for (const a of all) if (a.t === NS + ":ley_pump") a.fe = Math.min(20000, a.fe + 40 * 20 * Math.max(0.05, 1 - leyDist(a.x, a.z) / 96));
  wards = all.filter((s) => {
    if (s.t !== NS + ":ley_stake") return false;
    const pump = all.find((a) => a.t === NS + ":ley_pump" && a.d === s.d && a.fe >= 40 && Math.hypot(a.x - s.x, a.z - s.z) <= 24);
    if (pump) pump.fe -= 40;
    return !!pump;
  });
  devsSave(all);
}, 20);
// Flores Ley nascem sobre as linhas, perto de quem passa
system.runInterval(() => {
  for (const p of world.getAllPlayers()) {
    if (p.dimension.id !== "minecraft:overworld") continue;
    for (let n = 0; n < 40; n++) {
      const x = Math.floor(p.location.x) + rnd(49) - 24, z = Math.floor(p.location.z) + rnd(49) - 24;
      if (leyDist(x, z) > 2) continue;
      try {
        const top = p.dimension.getTopmostBlock({ x, z });
        if (!top || !/grass_block$|dirt|podzol/.test(top.typeId)) continue;
        const above = blockAt(p.dimension, x, top.location.y + 1, z);
        if (above?.isAir && Math.random() < 0.15) above.setType(NS + ":ley_flower");
      } catch {}
      break;
    }
  }
}, 200);
