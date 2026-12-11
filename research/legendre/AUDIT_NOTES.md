# Audit notes (working file)

## Sources obtained (arXiv, pdftotext in scratchpad/papers)
- [J] Järviniemi arXiv:2212.10965v2 (57 pp). [GM] Guth–Maynard arXiv:2405.20552. [TTY] Tao–Trudgian–Yang arXiv:2501.16779. [GT] Gafni–Tao arXiv:2505.24017.

## Ground truth established
- [J] Claim 5.1: ∫_{T1}^{2T1}|F M| ≪ Rx.  Sec 5.6: (5.7) |Tσ| ≪ A^{1-σA}B^{1-σB}C^{1-σC};
  (5.8) |Tσ| ≪ min(S^{-ε}A^{2-2σA}C^{2-2σC}, H'R A^{1-2σA}C^{1-2σC}) (B paired with M via HB Prop 2.2, needs no zeta factor in B).
  σ ≤ 4/5 by Lemma 5.8. Large-value input in [J] = Huxley Lemma 5.10 / (5.9).
- [J] Sec 4 Lemma 4.9 + Remark 4.10 + start of Sec 7: Heath-Brown decomposition (k=4) of any subset of the p_i is ALLOWED
  (μ-factors ≤ L_ζ=x^{1/4}; smooth factors > L_ζ are zeta factors). [J] Sec 7.2 itself does NOT use it for c=0.5 (uses it in 7.3, 7.4, Sec 8).
- Balanced split lemma (checked): HB pieces all ≤ 1/4, total L∈[α,β] ⇒ two groups with larger q1 ∈ [L/2, max(1/4, 2L/3)] ⇒ code range OK.
- [GM] Thm 1.1: R ≤ T^{o(1)}(N^2V^-2 + N^{18/5}V^-4 + T N^{12/5}V^-4), |b_n|≤1, no N–T restriction.  ✓ code.
- [GM] (12.1): |W| ⪅ N^{2-2σ}+N^{5-6σ}+T^{k/(k+1)}N^{(4-6σ)k/(k+1)}+N^{(5-6σ)4k/(4k+3)}T^{2/(4k+3)}+T^{4/3}N^{2-4σ}
  +T^{1/2}N^{3-4σ}+T N^{9/2-7σ}+T^{18/19}N^{(72-112σ)/19}. Ingredients: Prop 4.6, 6.1 (S2), 11.2 (S3; from Prop 11.1 which needs
  T^{3/4} ≤ N ≤ T). No σ restriction found. Re-derived all 8 terms from |W|^3 N^{6σ-3} ⪅ N^3+S2+S3. ✓ code (add_gm12_1), range N∈[T^{3/4},T] ✓.
- [GM] Prop 12.1: T^{5/6}≤N≤T, σ≥7/10: R ⪅ N^{2-2σ}+T^{1/2}N^{3-4σ}+inf_k(T^{k/(k+1)}N^{(4-6σ)k/(k+1)}+N^{(5-6σ)4k/(4k+3)}T^{2/(4k+3)}). ✓ code.
- [TTY] (13) Huxley, (14) Heath-Brown'79 LV≤max(2-2σ,10+τ-13σ), (15) Jutila LV≤max(2-2σ, τ+(4-2/k)-(6-2/k)σ, τ+(6-8σ)k). ✓ code.
  [TTY] Lemma 28 = generic Huxley subdivision (valid for LV, NOT for LV_ζ). Subdivision T1=N^γ, γ∈[1,4/3] of (12.1) is valid.
- For σ<1/2 every LV candidate has a term ≥ τ ⇒ no gain from out-of-range use.
- Convex combinations of valid bounds are valid (min ≤ convex comb.).

## Open items
- zeta_tablegen: Watt / BCR / DI / Bourgain inputs (DI formula unverifiable here; transfer zeta-sum ↔ ζ).
- sieve: singular (m=1) mass in boxes with Σα ≤ 1 < Σα+α_n treated as empty (also in [J] 7.2 text) — CHECK.
- role reversal 4D/3D validity; adaptivity; loss accounting.

## FINDING S (singular / m=1 mass) — CONFIRMED numerically (work/singular_check.py)
- [J] defines S(C,z) = #{k∈C: no prime factor < z}; k=1 counts. Discarded (n+2)-fold sums Σ S(A_{p1..p_{n+2}}, p_{n+2})
  contain N = p1···p_{n+2} exactly (cofactor 1) whenever Σα_i = 1 is reachable in the box.
- All such points satisfy Σα + α_n = 1 + α_n > 1 ⇒ [J] §7.2 "otherwise the sum is empty" and code process()
  (`sum_al_no_last + 2*al[n-1] > 1+EPS → return 0`) and discard_box (`uu<1 → 0`) drop them with ZERO loss.
- Identity test (a1,a2)=(0.40,0.30), θ=θ3=0.07: LHS ω(y/a2)/a2 = 3.3333; RHS without singular = −0.632; with = 3.3333.
  Singular 4-fold mass 3.97 > the level-2 mass 3.33 itself ⇒ n=2→4 decomposition can look profitable only because this is ignored.
- Correct singular density (units h/log x): ∫ dα1..dα_{n-1} / (α1···α_{n-1}·α_n), α_n = 1−Σ_{i<n}α_i, α_n∈[z_{p_{n-1}}, p_{n-1}).
  It is NOT a loss if F = P1···Pn (no H, no R) admits an (A,B,C) split certified by Prop 6.1/table (asymptotic exists).
- RESOLUTION for [J]-type n→n+2 decompositions: z_{p_{n+1}} = maxz_b > 0 needs Σ_{i≤n+1}β_i < 3/4 (Lemma 7.1), so the cofactor
  of p1..p_{n+1} exceeds 1/4; a singular p_{n+2} (= cofactor > 1/4) would violate p_{n+2} < p_{n+1} < ... (sum would exceed 3/4).
  Verified: rig7_sing (SING=1) gives identical LOSS and sing=0 for [J] rules at r=0.07. So [J]'s text is imprecise but its
  procedure is safe. MUST re-check for role-reversal boxes (they are built differently).

## UPDATE (session 2)
- FINDING S RETRACTED as a bug: every sum S(A_{p1..pn},p_n) may be restricted to its non-empty region
  (p1..pn*p_n <= x, a cross condition removable as in [J] Lemma 4.14 / short-interval decomposition) BEFORE the next
  Buchstab step. With that restriction the next-next-level singular (cofactor=1) terms cannot occur, and the code's
  continuous loss over the unrestricted box is an upper bound of the restricted loss. Same argument covers 3D RR's
  6-fold (p5 loop skips p4+2p5>alpha_I) and 4D RR (p5+p6<alpha_I automatically). The unrestricted identity test
  (work/singular_check.py) needed singular terms only because it decomposed over the empty region.
- 3D role reversal (exp_rr3d_n6): mathematically valid in my analysis (u3<2 => cofactor prime since s3_l>EPS excludes 1;
  reversed sum = sum_rest S(A_rest, sqrt(x/rest)); -S(A_rest,z_rev) asymptotic by Lemma 7.1 (maxz_b on rest upper bounds);
  +sum_p4 S(A_rest p4, p4) discarded or decomposed). Cross conditions on p_I become product conditions on the sifted
  variable's pieces -> removable by Perron twist (all k-pieces twisted by same w; zeta pieces become shifted partial
  sums). Loss formula meas_p3*beta_I*int omega(u4)/p4^2 checked. [J] never uses role reversal (Remark 7.6 'new ideas').
- Zeta table: Watt bound in 1/2-normalisation is T^{1+e}(1+M^2 T^{-1/2}) (the alternative T+T^{1/2}M would beat the
  twisted 4th moment barrier T^{1/4}) -> code form correct. BCR main term << T^{1+e} for |a_m|<=1 checked.
  Bourgain cut a0(s0-1/2)<=13/168 OK. Lemma 5.8 (sigma<=4/5) applies to zeta pieces too ([J] text).
  DI: NO_DI table byte-identical at r=0.054 N=1000 => irrelevant. NO_WATT_BCR: 216029 -> 214855 cells.
- RESULTS (rr3d_mt = exp_rr3d_n6 with N threads, identical output):
  r=0.057 HC200 KD1 ADAPT-1: 0.807887 [n2=0.551 n4=0.252 n6=0.0044]  (paper: 0.857773, settings unknown)
  r=0.057 same but ZC=0 (no zeta table): 0.908066
  r=0.054 all: 0.965784 [n2=0.674 n4=0.286 n6=0.006]   <-- below 0.055 with loss < 1
  r=0.050 all: 1.123796
- BUG M (confirmed, soundness): exact_ordered_meas (all three sieve programs, ORD=1 default) uses sum_{t>=c} L^t/t!
  for the last variable sharing an elementary interval with c-1 others; correct is sum_{t>=c} C(t-1,c-1) L^t/t!
  (= int_0^L e^s s^{c-1}/(c-1)! ds). Underestimates measure by 0.15%..5% in tests (work/meas_test2.py, nested quad).
  Fixed in src/rr3d_mt.cpp (binary rr3d_fix). Effect: r=0.057 0.807887->0.807319, r=0.054 0.965784->0.965206
  (decreases because strategy choices change; all values now true upper bounds).
- RR cross conditions, more careful: conditions on the reversed variable k=p_I (k in [P,P'], ordering with neighbours)
  are equivalent, via n=rest*k in A(m) (n=mH'(1+O(delta))), to m-dependent product conditions on rest (O(1) variables).
  Handle by splitting the m-range into (log x)^C ranges of relative width eta: within a range the coefficients are
  m-independent (Claim 5.1 per range, lengths unchanged => same certification), and the eta-boundary layer is a sieve
  sum of identical lengths restricted to a thin product range of rest => same asymptotic => contributes O(eta)*main.
  Exceptional sets add up to O(R x^{o(1)}). A written proof must spell this out; [J] does not use RR.
- ZSEARCH (direct certification of S(A_{p..},z') for z' in (0,p_n)) is valid ([J] 7.2 analysis only uses R_i <= z),
  but gave identical LOSS at r=0.053: failing top-end slices fail in the zeta-factor case (cofactor H~0.35 is a zeta
  sum; Prop 6.1(iii) needs B<1/2, C<1/4+r; e.g. p2+p3=0.305 > 0.303), which does not depend on z'. RR does not help
  there either (p1 ~ q ~ 0.35 symmetric). Box resolution matters: ADAPT=-3 at r=0.053 -> 0.959877 (vs 1.000345).

## UPDATE (session 3)
- RESULT: r=0.052 ADAPT=-3 (rr3d_fix, N=1000, 1/HC=200, KD=1): LOSS=0.999345 [n2=0.668 n4=0.322 n6=0.0096] (631 s, 3 thr).
  r=0.051 ADAPT=-3: 1.029704. So with the measure-fixed paper code the threshold is r ~ 0.0520.
- ADAPT soundness: process_n2_adaptive (ADAPT<0) replaces a box that had n2 loss by the sum over its 4 sub-boxes
  (exact partition, each child an independent upper bound); n4 adaptivity likewise (2 widest dims). Sound.
- CORRECTION to the session-2 note on ZSEARCH: re-running work/why.cpp on the failing slice
  (p1 .3455-.3480, p2 .1505-.1530, p3 .1518-.1521, r=0.053) shows the ZETA case is certified (zeta table,
  both H-steps), and the slice fails in the ZETA-FREE case: crude (P1,P2,P3,Q) and careful both fail.
- FINDING R1 (over-conservative, not unsound): p75() starts with `if (Al<EPS||Bl<EPS||Cl<EPS) return false`.
  In careful_rec the R_1 interval is bisected from [0, rmax]; the lowest piece always has rl=0, so a group made of
  R_1 alone is never accepted there. But R_1 is a prime polynomial over [z_1, z) (z_1 = exp(log x/(loglog x)^5),
  [J] sieves out p<z_1 at the start), and Prop 6.1(i)/(ii) only require A,B,C >= z_1 (the saving C^{2-2sigma_C}
  >= z_1^{2(log x)^{-4/5}} beats S^eps). [J] 7.2 says the careful strategy exists precisely to have "the short
  polynomial R_1 at our disposal". careful_rec is only called when sum_be < 3/4 (zeta-free => k>=1, R_1 exists).
  Fix (env R1NT=1, src/rr3d_ext.cpp): any_abc_arr_nt/pred_nt/p75_nt skip the EPS test for the group containing
  R_1 only (HB pieces q2 with lower bound 0 keep the test; the table path tab_ok is unchanged).
  Effect on the failing slice: careful(R1<=0.05)=1 with R1NT=1 (0 without), so ZSEARCH now finds z'~0.05
  (grouping (P1P2, P3Q, R1) ~ (0.50, 0.50, 0+) is Prop 6.1(i) with A,B >= x^{1/2-r}).
- BUG Z (my own ZSEARCH, session 2): zsearch() bisected z' up to p3_u (slices) / be[n-1] (process). The identity
  S(A_d,p) = S(A_d,z') - sum_{z'<=q<p} S(A_dq,q) needs z' <= p for every p in the box; for p < z' the true value is
  S(A_d,z') + sum_{p<=q<z'} S(...) >= S(A_d,z'), i.e. the code's upper bound for a negative-sign term would be too
  small (unsound). Harmless so far (ZSEARCH alone changed nothing), but with R1NT it fires. FIXED: cap at p3_l /
  al[n-1] / p4_l. The paper's own maxz_b levels are safe: maxz_b is monotone (adding a variable can only shrink it),
  so z3 = maxz_b(b1,b2,p3u) <= maxz_b(b1,b2) <= r-eps <= p2 and z3 <= p3_l for every decomposed slice.
  The run r1nt_053_a1 = 0.964542 used the flawed search and is discarded (kept as runs/..._FLAWED_zcap.txt).
- RRZS (env, new): in role_reversal_3d, if maxz_b(rest) fails, use zsearch on the reversed configuration
  (z' up to x^{be_I/2} is valid because the reversed variable's upper sieve level is fixed there; S(A_rest, z')
  certified directly as in [J] 7.2 with R_i <= z'); in rr3_p4_rec the level z4 is capped at p4_l.
- RESULT: r=0.051 ADAPT=-3 with ZSEARCH(capped)+R1NT+RRZS, default tables: LOSS=0.992734
  [n2=0.659 n4=0.327 n6=0.0065] (797 s, 4 thr).  (old code at the same settings: 1.029704.)
- TABLE (src/tablegen_flags.cpp = tablegen_v3_opt2 + env TG_DEPTH, TG_SPLIT58; defaults reproduce the original
  r=0.051 N=1000 table byte for byte). TG_SPLIT58: (5.8) is a condition on the single number |T_sigma|
  (|T_sigma| << min(S^-eps A^{2-2sA}C^{2-2sC}, H'R A^{1-2sA}C^{1-2sC}), [J] p.33), every candidate is an upper bound
  for that same number, so on a sigma-leaf it suffices that some candidate meets t1(X) and some (possibly other)
  candidate meets t2(X). Pointwise this equals the original same-candidate test (min_c U_c <= min(t1,t2)); the gain
  is only at leaf granularity, like a deeper recursion. TG_DEPTH=9 TG_SPLIT58=1 at r=0.051: 33206 -> 33915 cells.
- RESULT: r=0.050 ADAPT=-3, all improvements, depth-9 GM table: LOSS=1.011968 (fails by 1.2%).
- HB grid (env HB_STEP default 0.005, JSTEP default 0.01): each check is a conjunction over sub-intervals of the
  Heath-Brown piece lengths, and every sub-check is monotone under shrinking intervals, so a finer grid is sound and
  can only certify more. Defaults reproduce the previous binary exactly (r=0.057, 1/HC=50: 1.191108 both);
  HB_STEP=0.002 JSTEP=0.005 gives 1.182820 there.
- Zeta table generator: TG_DEPTH/TG_SPLIT58 added (X restricted to the non-zeta factors 1,2 as before);
  defaults reproduce z0.050_1000.bin byte for byte.

## UPDATE (session 4, 2026-12-11)
- RESULT: r=0.048 medium (ADAPT=-2 P3A=3 N4A=2), all switches (ZSEARCH R1NT RRZS RR4CHK RR3C RR3C3 ZRAISE PCD TAB3
  RRH=0.005 RRD=6 RRMEAS=2 DISCK=3), N=2000 tables: LOSS=0.926886 [n2 0.248 n4 0.664 (rr3 0.422) n6 0.015].
  Per-box min with the coarse run: 0.926824. results/r048_medium_all.txt (+ per-box log).
- Level-1 raise (S(A_p, z_p) with z_p > x^r certified directly): only p >= x^0.453 reaches z_p ~ x^0.09-0.11;
  those boxes already have loss 0; straddling boxes hold 0.0014. Not implemented.
- Reason 15 (RR3C budget failures): both parts always had a sieve level, but the reversed variable is long
  (~x^0.48) with z' ~ x^r, so u ~ 10 and the Buchstab remainder is several times the main term
  (median loss/budget 2.82 prime part, 1.16 composite part). Only better certification would help.
- Cross conditions (R050 report appendix B): [J] Lemma 4.7 writes the z-rough cofactor as r q1..qn' h with no
  condition on h; Lemma 4.14 removes O(1) cross conditions among the n_ij and r_i by short-interval
  decomposition. Role-reversal conditions on the reversed variable k involve h (k = r q.. h); with m split into
  (log x)^C pieces of relative width eta they become monomial conditions on the remaining variables (same type as
  [J] (4.15)) plus an eta boundary layer that is itself a certified sum with O(eta) main term. Exceptions
  O(R (log x)^O(1)). Same for the "cofactor >= p_n" restriction, RR3C/RR3C3, PCD (no h at all), ZRAISE.
- Barrier check: at (1/3,1/3,1/3), sigma=0.7 the (5.7) target is N^{0.9} for one factor N=x^{1/3}=T^{2/3}
  (tau = 3/2); GM gives LV(0.7,1.5) = 1.1 (T-term), MVT the same; DH would give 0.6. Nothing better is known
  in this range (TTY 2025 framework; Lipschitz subdivision does not help).
- ADMIN (env, new, default 0): with ADAPT<0 keep min(whole-box, sum of four sub-boxes); both valid bounds.
  When the whole-box value is kept, its loss counters and diagnostic records are restored too.
  Default (ADMIN=0) identity: 120 random r=0.048 boxes, medium settings, all switches: LOSS 0.0296937422
  with the previous binary and with the new one (per-box columns identical).
