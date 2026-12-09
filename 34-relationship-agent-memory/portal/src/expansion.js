// Shared by the local API (live mode) and the replay view: rebuild the graph
// expansion step of the read path from a user's subgraph and an ask result.
// 1-hop: edges from the user ("我") to each seed person; 2-hop: edges between
// a seed and someone else (e.g. 张伟 -配偶-> 陈静). Each edge is marked valid or
// not at the question's as_of date, the same rule the reranker uses.
export function expansion(g, ask) {
  const byId = Object.fromEntries(g.persons.map((p) => [p.id, p]));
  let seeds = (ask.matched || []).map((m) => byId[m.person_id]?.name).filter(Boolean);
  if (!seeds.length) seeds = (ask.ranked_people || []).map((p) => p.name);
  const asOf = ask.as_of || new Date().toISOString().slice(0, 10);
  const validAt = (r) => r.valid_from <= asOf && (!r.valid_to || r.valid_to > asOf);
  const tag = (r) => ({ ...r, valid_at_as_of: validAt(r) });
  const isSelf = (n) => n === '我';
  const hop1 = g.relations.filter((r) => isSelf(r.from_name) && seeds.includes(r.to_name)).map(tag);
  const hop2 = g.relations.filter((r) => !isSelf(r.from_name)
    && (seeds.includes(r.from_name) || seeds.includes(r.to_name))).map(tag);
  return { as_of: asOf, seeds, hop1, hop2 };
}
