// Static data: relation type labels (from src/relmem/ontology.py) and the
// recorded results of the 2026-12-09 run, used by 示例回放 so the portal still
// works after ./cleanup.sh has removed the AWS resources.

export const REL_ZH = {
  colleague: '同事', former_colleague: '前同事', boss: '上司', subordinate: '下属',
  partner: '恋人', ex_partner: '前任', spouse: '配偶', ex_spouse: '前配偶',
  friend: '朋友', close_friend: '好友', former_friend: '绝交的朋友',
  parent: '父母', child: '子女', sibling: '兄弟姐妹', relative: '亲戚',
  classmate: '同学', teammate: '球友/队友', neighbor: '邻居', acquaintance: '认识的人', other: '其他',
};
export const relZh = (t) => REL_ZH[t] || t;

const files = import.meta.glob('../../results/*.json', { eager: true, import: 'default' });
export const result = (name) => files[`../../results/${name}`];
export const resultNames = () => Object.keys(files).map((k) => k.split('/').pop()).sort();

import conversations from '../../data/conversations.json';
import durations from '../../results/01_write_durations.txt?raw';
import llmCalls from '../../results/01_write_llm_calls.txt?raw';
export { conversations, durations, llmCalls };

export const USERS = [
  { user: 'alice', tenant: 'acme' },
  { user: 'carol', tenant: 'acme' },
  { user: 'bob', tenant: 'globex' },
];

export const ASK_PRESETS = {
  alice: ['我现在和王磊是什么关系？', '我和王磊的关系是怎么变化的？', '这周末想组个聚会，该叫谁？',
    '2025年底的时候我和李娜是什么关系？', '张伟的老婆最近怎么样了？', '小王最近在忙什么？', '我和王建国熟吗？'],
  carol: ['我现在和王磊是什么关系？', '帮我修电脑的是谁？'],
  bob: ['王磊是谁？', '张伟的老婆怎么样了？'],
};

export const CHAT_PRESETS = [
  { user: 'alice', text: '今天张伟说陈静生了个女儿，母女平安，下周去医院看看他们。' },
  { user: 'alice', text: '王建国下个月要调去北京分公司了，部门给他办了欢送会。' },
  { user: 'carol', text: '陈晨这周转正了，我们几个请他吃了顿火锅。' },
];
