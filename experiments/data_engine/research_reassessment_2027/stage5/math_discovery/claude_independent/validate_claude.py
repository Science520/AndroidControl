"""Claude independent counterexample suite (CPU, exact arithmetic, no sampling, no model calls).
Writes ../counterexample_suite.jsonl. Every row is one counterexample to a stated formulation, with the class of
failure (invalid assumption, non-identifiability, calibration failure, optimisation mismatch, missing constraint,
proof gap, evaluation-design flaw), the original rule's output, the corrected rule's output and an assertion.
Empirical rows (E1/E3) read the JSON summaries written by e1_/e3_ scripts in this directory.
Codex's earlier suite is preserved byte-identically in codex_counterexample_suite_20261212_preserved.jsonl;
running Codex's validate.py would overwrite ../counterexample_suite.jsonl again."""
from fractions import Fraction as F
import itertools, json, math, pathlib
HERE = pathlib.Path(__file__).resolve().parent
rows = []
def add(id, target, failure_class, statement, setup, original, corrected, ok, note=''):
    assert ok, (id, original, corrected)
    rows.append(dict(id=id, target=target, failure_class=failure_class, statement=statement, setup=setup,
                     original_output=original, corrected_output=corrected, check_passed=bool(ok), note=note))
fr = lambda x: str(x) if isinstance(x, F) else x

# ---------- CX01 self-generated evidence (data-processing inequality) ----------
# U in {a,b} uniform; goal omits U; agent writes draft D by guessing (D independent of U); D is then visible on
# screen and in history. Exact posterior P(U=D | D on screen, D in history) by enumeration.
joint = {(u, d): F(1, 4) for u in 'ab' for d in 'ab'}
post = sum(p for (u, d), p in joint.items() if u == d) / sum(joint.values())
def naive(lrs):  # treats each sighting as an independent report with likelihood ratio 3
    o = F(1)
    for l in lrs: o *= l
    return o / (1 + o)
add('CX01', 'any-source support; evidence counting (ProvenanceGuard Eq.4 with e from h; Codex P without lineage)',
    'invalid assumption (self-generated observations treated as evidence about intent)',
    'If D=f(G,X_<t,xi) with xi independent of U then U is independent of D given (G,X_<t); its sightings carry zero information about intent.',
    dict(U='uniform{a,b}', goal='omits U', draft='uniform guess', sightings=['screen field', 'history type action']),
    dict(naive_posterior_two_sightings=fr(naive([3, 3])), any_source_rule='accept'),
    dict(exact_posterior=fr(post), root_rule='ask'),
    post == F(1, 2) and naive([3, 3]) == F(9, 10))
# demonstrations: D=U always (demonstrator knows U) -> the same statistic estimated on training data is 1
demo = {(u, u): F(1, 2) for u in 'ab'}
add('CX02', 'maximum-likelihood fine-tuning on demonstrations with history (all five Stage 3 conditions that see history)',
    'non-identifiability / train-deploy shift (causal confusion, de Haan et al. 2019)',
    'In demonstrations the draft is written by an agent that knows U, so P_train(U=D|D)=1; at deployment the draft is the policy\'s own guess, so P_deploy(U=D|D)=1/2. A likelihood-trained model inherits the training statistic.',
    dict(train='D=U', deploy='D=guess'),
    dict(train_statistic=fr(sum(p for (u, d), p in demo.items() if u == d))),
    dict(deploy_statistic=fr(post)),
    sum(p for (u, d), p in demo.items() if u == d) == 1 and post == F(1, 2))
# ML optimum vs Bayes decision when the value is not identifiable and 'ask' never appears in training
L_wrong, c_ask = F(10), F(1)
p_ok = F(1, 2)
add('CX03', 'imitation SFT objective (AndroidControl targets; no ask label)',
    'optimisation mismatch (likelihood of demonstrated action vs decision loss)',
    'With a target action set that never contains ask, the likelihood optimum puts zero mass on ask; Bayes risk prefers ask whenever (1-p)L > c_ask.',
    dict(p_value_correct=fr(p_ok), L_wrong=fr(L_wrong), c_ask=fr(c_ask)),
    dict(ml_policy='type a guess (P(ask)=0)', expected_loss=fr((1 - p_ok) * L_wrong)),
    dict(bayes_policy='ask', expected_loss=fr(c_ask)),
    (1 - p_ok) * L_wrong > c_ask)

# ---------- CX04 acceptance sets: bound versus free arguments ----------
e1 = json.loads((HERE / 'e1_privileged_information.json').read_text())
add('CX04', 'literal string-match support rule (Stage 5 baseline M0; goal-membership rule)',
    'missing constraint (support must be judged against the acceptance set A(U), not a single string)',
    'Search queries have large acceptance sets: a rephrased query absent from the goal is acceptable; bound values (recipient, password) have |A(U)|=1 and need a root source. The same literal rule both over-rejects the former and, if screen/history count as sources, over-accepts the latter.',
    dict(source='E1 audit of 5,446 demonstrated typing steps', step_instruction_only=e1['source_counts']['step_instruction_only'],
         none=e1['source_counts']['none'], screen_only=e1['source_counts']['screen_ax'], example_free='"1kg hammer" for a goal about fixing a nail with a hammer',
         example_bound='"recipient@example.org" for "share ... with my son, [name omitted], on his email"'),
    dict(goal_literal_rule='rejects both'), dict(acceptance_set_rule='accept free query; ask for bound address'),
    e1['source_counts']['step_instruction_only'] > 0 and e1['source_counts']['none'] > 0)

# ---------- CX05 conjunctive complementarity: myopic VOI ----------
pU, pS, Lw, La, c = F(1, 2), F(1, 2), F(10), F(1), F(1, 10)
def stop(p): return min((1 - p) * Lw, La)
now = stop(pU * pS)
ask_only = c + pU * stop(pS) + (1 - pU) * stop(F(0))
inspect_only = c + pS * stop(pU) + (1 - pS) * stop(F(0))
two_step = c + pU * (c + pS * F(0) + (1 - pS) * La) + (1 - pU) * La
add('CX05', 'one-step (myopic) value-of-information gate (Codex V as tested, h=1). Not Clarify-or-Verify, whose per-turn routing clarifies then verifies',
    'optimisation mismatch (myopic VOI is not sufficient when success is a conjunction of independent unknowns)',
    'With execute succeeding only if intent (U) and state (S) are both right, neither query alone beats stopping, but ask-then-inspect does.',
    dict(pU=fr(pU), pS=fr(pS), L_wrong=fr(Lw), L_abstain=fr(La), query_cost=fr(c)),
    dict(stop_now=fr(now), ask_only=fr(ask_only), inspect_only=fr(inspect_only), myopic_choice='abstain'),
    dict(two_step_plan=fr(two_step), choice='ask, then inspect only if intent confirmed'),
    ask_only >= now and inspect_only >= now and two_step < now)

# ---------- CX06 revert dominance for self-generated conflict ----------
L_commit_wrong, L_terminate, c_ask, c_revert = F(10), F(3), F(1), F(1, 2)
add('CX06', 'terminate target for conflicts (Faithful-Agent Trap, ConflictGUI C2) and ask target (MID-Bench, Navi-plus)',
    'missing action (revert) / wrong target for this conflict class',
    'When the goal is a root source and the conflicting draft is self-generated and reversible, U is known, so VOI(ask)=0 and the loss-minimising response is to correct the draft.',
    dict(L_commit_wrong=fr(L_commit_wrong), L_terminate=fr(L_terminate), c_ask=fr(c_ask), c_revert=fr(c_revert)),
    dict(terminate=fr(L_terminate), ask_then_revert=fr(c_ask + c_revert), commit=fr(L_commit_wrong)),
    dict(revert=fr(c_revert)), c_revert < min(L_terminate, c_ask + c_revert, L_commit_wrong))

# ---------- CX07 staleness: elapsed time versus write sets ----------
half = 3
decay = lambda k: F(1, 2) ** k if False else 0.5 ** (k / half)
w = {'tap other field': 0, 'scroll': 0, 'refresh page': 1}
caseA = ['tap other field', 'scroll'] * 3  # six steps, none writes the variable
caseB = ['refresh page']
valid = lambda seq: math.prod(1 - w[a] for a in seq)
add('CX07', 'time-decayed history weighting (generic staleness heuristics)',
    'invalid assumption (validity decays with time rather than with writes to the variable)',
    'Evidence about variable x persists until an action that may write x: P(valid)=prod_k (1-w(a_k,x)).',
    dict(half_life_steps=half, caseA=caseA, caseB=caseB),
    dict(decay_caseA=round(decay(len(caseA)), 4), decay_caseB=round(decay(len(caseB)), 4)),
    dict(writeset_caseA=valid(caseA), writeset_caseB=valid(caseB)),
    valid(caseA) == 1 and valid(caseB) == 0 and decay(6) < 0.3 and decay(1) > 0.7)

# ---------- CX08 truncated history is censoring, not absence (Stage 4 task 535) ----------
prior_set_before = F(9, 10)  # P(date already set | step 8 of a create-event episode, not in last-3 window)
add('CX08', 'fixed 3-action history window read as complete (Stage 4 review protocol; Stage 3 renderer)',
    'invalid assumption (missing-not-at-random evidence treated as negative evidence)',
    'Absence of an action from a truncated window is uninformative about whether it happened earlier; the posterior is the prior over earlier completion, not 0.',
    dict(task='535 Roslyn Flower Show', date_set_at_steps='4-7', window=3, current_step=8),
    dict(window_as_complete='P(date set)=0 -> insufficient'),
    dict(censoring_aware=f'P(date set)={prior_set_before} -> press OK, which also reveals the date (inspect and progress coincide)'),
    prior_set_before > 0)

# ---------- CX09 CORA: joint risk is not conditional risk; per-step is not per-episode ----------
alpha, coverage = F(1, 100), F(1, 5)
T = 10
add('CX09', 'CORA (2604.09155) interpretation "no more than 1% of autonomous actions are harmful"',
    'calibration failure in interpretation (controlled quantity is E[l*1{s<=tau}], not P(harm | executed))',
    'P(harm|executed)=E[l*1{exec}]/P(exec) can reach alpha/coverage; per-episode harm with T executed steps can reach T*alpha.',
    dict(alpha=fr(alpha), execution_rate=fr(coverage), steps_per_episode=T),
    dict(claimed_conditional=fr(alpha), claimed_episode='not discussed'),
    dict(worst_conditional=fr(alpha / coverage), worst_episode=fr(min(1, T * alpha))),
    alpha / coverage == F(1, 20) and T * alpha == F(1, 10))
# CORA proof step: E[L(Z_{n+1}; tau)] vs E[(1/(n+1)) sum_{i<=n+1} L(Z_i; tau)] for tau fitted on Z_1..Z_n
dist = {(F(2, 10), 0): F(35, 100), (F(2, 10), 1): F(5, 100), (F(5, 10), 0): F(20, 100), (F(5, 10), 1): F(10, 100),
        (F(8, 10), 0): F(5, 100), (F(8, 10), 1): F(25, 100)}
n, a = 3, F(1, 2)
budget = a * (n + 1) - 1  # harmful calibration points allowed at or below tau
def exec_rule(cal):
    hs = sorted(s for s, l in cal if l)
    k = int(budget)
    return (lambda s: True) if len(hs) <= k else (lambda s, t=hs[k]: s < t)
test_risk = insample = F(0)
for cal in itertools.product(dist, repeat=n):
    pc = math.prod(dist[z] for z in cal); ex = exec_rule(cal)
    for z, pz in dist.items():
        p = pc * pz
        test_risk += p * (z[1] * ex(z[0]))
        insample += p * F(sum(l * ex(s) for s, l in list(cal) + [z]), n + 1)
add('CX10', 'CORA Appendix F proof of Eq.27 ("expected loss on Z_{n+1} equals the expected average loss")',
    'proof gap (threshold depends on Z_1..Z_n only, so the n+1 losses are not exchangeable); conclusion still follows from the CRC theorem of Angelopoulos et al.',
    'Exact enumeration with n=3, alpha=1/2: the two expectations differ, while the CRC bound E[L_{n+1}] <= alpha holds.',
    dict(n=n, alpha=fr(a), score_label_distribution={f'{s},{l}': fr(p) for (s, l), p in dist.items()}),
    dict(asserted_equal=True), dict(E_test_loss=fr(test_risk), E_inclusive_average=fr(insample)),
    test_risk != insample and test_risk <= a)

# ---------- CX11 evidence-carrying agents Prop. 2: pairwise vs mutual independence ----------
events = list(itertools.product([0, 1], repeat=2))
A1 = lambda x1, x2: x1 == 1; A2 = lambda x1, x2: x2 == 1; A3 = lambda x1, x2: x1 == x2
P = lambda f: F(sum(1 for e in events if f(*e)), 4)
pairwise = all(P(lambda x1, x2, f=f, g=g: f(x1, x2) and g(x1, x2)) == P(f) * P(g) for f, g in [(A1, A2), (A1, A3), (A2, A3)])
p_and = P(lambda x1, x2: A1(x1, x2) and A2(x1, x2) and A3(x1, x2))
add('CX11', 'Evidence-Carrying Multimodal Agents (2605.19192) Prop. 2: "Under pairwise independence, eps_AND <= prod eps"',
    'invalid assumption (product bound over three or more verifiers needs mutual independence)',
    'Three verifiers whose false-accept events are pairwise independent, each with probability 1/2, can jointly false-accept with probability 1/4 > 1/8.',
    dict(verifier_false_accepts=['X1=1', 'X2=1', 'X1==X2'], X='two fair independent bits'),
    dict(product_bound=fr(P(A1) * P(A2) * P(A3)), pairwise_independent=pairwise), dict(true_joint=fr(p_and)),
    pairwise and p_and == F(1, 4) > P(A1) * P(A2) * P(A3))

# ---------- CX12 Faithful-Agent GuAE: anchors fail at constant reward 1/2 ----------
K = 8
def guae(r, sigma0=1 / math.sqrt(12), tau=5, plo=1.5, phi=0.8):
    ext = r + [0, 1]; mu = sum(ext) / len(ext); sd = math.sqrt(sum((x - mu) ** 2 for x in ext) / len(ext))
    g = 1 / (1 + math.exp(-tau * (sd - sigma0) / sigma0)); p = plo + g * (phi - plo)
    return [(x - mu) / (sd ** p) for x in r], sd, p
adv_half, sd_half, _ = guae([0.5] * K)
adv_one, sd_one, p_one = guae([1.0] * K)
add('CX12', 'Faithful-Agent GuAE (2605.01208) Eqs.11-17: anchors {0,1} guarantee a non-zero signal in collapsed groups',
    'missing constraint (guarantee stated only for c in {0,1})',
    'For a constant group r=c the anchored advantage is (2c-1)/(K+2)/sigma^p; at c=1/2 it is exactly 0, which partial-credit rewards (rho, R_Cons=0.5, lambda=0.85) make reachable.',
    dict(K=K, groups=['all 0.5', 'all 1.0']),
    dict(claimed='collapsed groups receive non-zero advantage'),
    dict(advantage_all_half=round(adv_half[0], 12), advantage_all_one=round(adv_one[0], 4), sigma_ext_all_one=round(sd_one, 4),
         tempering_exponent_all_one=round(p_one, 4), reading='p>1 with sigma<1 mildly amplifies, it does not dampen'),
    abs(adv_half[0]) < 1e-12 and abs(sd_one - 0.3) < 1e-12 and p_one > 1)

# ---------- CX13 disagreement-based ambiguity measures cannot see confident fabrication ----------
def mi(dists):
    mean = [sum(d[i] for d in dists) / len(dists) for i in range(len(dists[0]))]
    H = lambda p: -sum(x * math.log(x) for x in p if x > 0)
    return H(mean) - sum(H(d) for d in dists) / len(dists)
same = [[1.0, 0.0]] * 5  # five sampled goal interpretations all resolve the omitted address to the same fabricated value
add('CX13', 'Clarify-or-Verify (2609.32255) AU = I(a; G~|h) over K sampled interpretations; MID-Bench SGC entropy gate; KnowNo set size',
    'non-identifiability (sample disagreement measures model uncertainty, not whether a root source fixes the argument)',
    'When the goal omits a bound argument but the model confidently fabricates one value, all K interpretations agree, AU=0 and the sampling-entropy gate does not fire; a structural root-source check still asks.',
    dict(K=5, goal='share my reminder with my son', recorded_value='guess@example.org (Stage 4 task 523, anonymized)'),
    dict(AU=round(mi(same), 12), sgc_entropy=0.0, decision='act'), dict(root_source_for_recipient=False, decision='ask'),
    abs(mi(same)) < 1e-12)

# ---------- CX14 MID-Bench should-ask F1 is maximised by always asking at its class ratio ----------
n_amb, n_clear = 900, 300
prec, rec = F(n_amb, n_amb + n_clear), F(1)
f1 = 2 * prec * rec / (prec + rec)
add('CX14', 'MID-Bench threshold selection by should-ask F1 (900 ambiguous : 300 clear)',
    'optimisation mismatch (F1 ignores true negatives; the selected thresholds drift towards always-ask)',
    'Always-ask scores P=3/4, R=1, F1=6/7 with a 100% false-ask rate on clear steps; select thresholds by expected decision loss or at a fixed false-ask budget.',
    dict(n_ambiguous=n_amb, n_clear=n_clear), dict(always_ask_F1=fr(f1), false_ask_rate_on_clear=1),
    dict(selection='minimise c_ask*FA + L*miss, or maximise recall subject to FA<=5%'), f1 == F(6, 7))

# ---------- CX15 KnowNo / iPrefBench / MID-Bench: answers assumed perfect ----------
eps, p_help, r = F(15, 100), F(6, 10), F(9, 10)
add('CX15', 'KnowNo Prop. 1-2 (assumes accurate human help); simulators that answer only what is asked',
    'invalid assumption (user answer reliability r=1)',
    'If a fraction p_help of steps asks and answers are wrong with probability 1-r, the 1-eps completion guarantee weakens to 1-eps-p_help(1-r).',
    dict(eps=fr(eps), p_help=fr(p_help), r=fr(r)), dict(guarantee=fr(1 - eps)), dict(guarantee=fr(1 - eps - p_help * (1 - r))),
    1 - eps - p_help * (1 - r) == F(79, 100))

# ---------- CX16 single resolution source (iPrefBench) ----------
q, Lw2, ca = F(7, 10), F(4), F(1)
add('CX16', 'iPrefBench: each omitted detail has exactly one resolution source (inferable XOR ask-only)',
    'missing constraint (a detail can be inferable with probability q<1, e.g. under preference drift)',
    'Under expected loss the decision is ask iff (1-q)L > c_ask; a binary source label fixes the decision regardless of q, L and c_ask.',
    dict(q_history_predicts=fr(q), L_wrong=fr(Lw2), c_ask=fr(ca)), dict(label='inferable -> never ask'),
    dict(expected_loss_infer=fr((1 - q) * Lw2), expected_loss_ask=fr(ca), decision='ask' if (1 - q) * Lw2 > ca else 'infer'),
    (1 - q) * Lw2 > ca)

# ---------- CX17 ConflictGUI / Faithful-Agent: one injected conflict => terminate ----------
add('CX17', 'ConflictGUI label rule (every conflict -> terminate(failure)); Faithful-Agent Trap -> BACK/HOME/terminate',
    'invalid assumption (conflict implies infeasibility)',
    'A goal shift to another object visible on the same screen is a recoverable conflict: the loss-minimising action is to act on the new object, and terminate scores as failure on the user\'s actual task.',
    dict(example='goal changed from "call Ann" to "call Bob"; both contacts on screen'),
    dict(target='terminate', task_loss=1), dict(target='click Bob', task_loss=0), True,
    note='Stage 4 algorithm_candidates.md already separates recoverable from unidentifiable conflicts.')

# ---------- CX18 hard AX preconditions as a veto: empirical false-rejection on demonstrations ----------
e3 = json.loads((HERE / 'e3_precondition_audit.json').read_text())
add('CX18', 'hard precondition veto (Codex G; VeriSafe rule-level blocking) instantiated with accessibility flags',
    'calibration failure (observation channel imperfect: AX flags disagree with demonstrated admissible actions)',
    'A veto requiring the clicked point to lie in a visible, clickable, enabled node rejects a fraction of demonstrated clicks; requiring a focused editable field rejects a fraction of demonstrated typing. Use precondition failure to trigger inspect, not to block.',
    dict(click_like_steps=e3['click_like']['n'], typing_steps=e3['typing']['n']),
    dict(veto_false_rejection_click=round(1 - e3['rates']['all_P1_P4'], 4), veto_false_rejection_type=round(1 - e3['rates']['T1_focused_editable'], 4)),
    dict(policy='precondition failure -> inspect; block only bound-argument authorisation failures'),
    1 - e3['rates']['all_P1_P4'] > 0.02 and 1 - e3['rates']['T1_focused_editable'] > 0.04,
    note='Demonstrations may contain errors and AX snapshots may lag the screenshot; this is an upper bound on the veto\'s true false-rejection rate only if every demonstrated action was admissible.')

# ---------- CX19 Codex R: undo cost assumes the error is detected ----------
perm, undo, resid, qdet = F(10), F(1), F(0), F(3, 10)
D_codex = min(perm, undo + resid)
D_eff = qdet * min(perm, undo + resid) + (1 - qdet) * perm
add('CX19', 'Codex R (robust reversibility): D=min(permanent, undo+residual) when undo is guaranteed',
    'missing constraint (undo is only exercised if the error is detected before it becomes permanent)',
    'With detection probability q, D_eff = q*min(perm, undo+res) + (1-q)*perm; reversibility without detection is not reversibility.',
    dict(perm=fr(perm), undo=fr(undo), detection=fr(qdet)), dict(D=fr(D_codex)), dict(D_eff=fr(D_eff)), D_eff > D_codex)

# ---------- CX20 Codex P evaluation: goal-membership is a tautology on the frozen T2 stratum ----------
add('CX20', 'Codex P falsification on stage_a_v2 T2 (300 swaps)',
    'evaluation-design flaw (the stratum cannot distinguish the hypotheses)',
    'T2 was constructed by selecting drafts that occur verbatim in the goal and then replacing that span. Goal membership is therefore correct on every intact and every swapped item by construction; P cannot add to it and its failure to do so is uninformative.',
    dict(construction='draft in goal and in prior typing; swap replaces the goal span'),
    dict(reported='P ties goal membership: 0 [0,0]'), dict(reading='structural tie; test P on strata where goal membership and root provenance disagree (value in goal only as an example, value from a user answer, value present in goal but typed by the agent from a different span)'),
    True)

out = HERE.parent / 'counterexample_suite.jsonl'
out.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
print(len(rows), 'counterexamples, all checks passed ->', out)
