# Supplemental Results {#sec:supplemental_results}

## Exploratory Pairwise Domain Comparisons

Table \ref{tab:pairwise_domain} presents pairwise comparisons of per-term semantic entropy between all Ento-Linguistic domains using Welch's two-sample $t$-tests. Raw $p$-values are computed from the $t$-distribution with Satterthwaite-approximated degrees of freedom; adjusted $p$-values correct for 15 simultaneous comparisons using the Benjamini-Hochberg (BH) procedure at $q = 0.05$. The effect size $d$ is a small-sample bias-corrected (Hedges-type) standardized difference. Conventional benchmarks of about 0.2, 0.5 and 0.8 \citep{cohen1988statistical} are rules of thumb that are not calibrated for these overlapping, dependent groups. Domain descriptives entering these tests are per-term valid-entropy means with exclusions counted.

\begin{table}[h]
\centering
\small
\begin{tabular}{|l|l|c|c|c|c|c|}
\hline
\textbf{Domain A} & \textbf{Domain B} & \textbf{$t$} & \textbf{$p$ (raw)} & \textbf{$p$ (BH)} & \textbf{Std.\ diff.\ $d$} & \textbf{Sig.\ (BH)} \\
\hline
Behavior \& Identity & Economics & -0.9801 & 0.3312 & 0.4516 & -0.2166 & no \\
Behavior \& Identity & Kin \& Relatedness & -0.1601 & 0.8736 & 0.8736 & -0.0402 & no \\
Behavior \& Identity & Power \& Labor & 1.2093 & 0.2289 & 0.4516 & 0.2101 & no \\
Behavior \& Identity & Sex \& Reproduction & 0.1864 & 0.8525 & 0.8736 & 0.0337 & no \\
Behavior \& Identity & Unit of Individuality & 2.3743 & 0.0192 & 0.1442 & 0.3793 & no \\
Economics & Kin \& Relatedness & 0.6153 & 0.5417 & 0.6772 & 0.1781 & no \\
Economics & Power \& Labor & 2.0805 & 0.0423 & 0.1586 & 0.4216 & no \\
Economics & Sex \& Reproduction & 1.1366 & 0.2603 & 0.4516 & 0.2350 & no \\
Economics & Unit of Individuality & 3.1260 & 0.0031 & 0.0464 & 0.5875 & yes \\
Kin \& Relatedness & Power \& Labor & 1.0421 & 0.3045 & 0.4516 & 0.2457 & no \\
Kin \& Relatedness & Sex \& Reproduction & 0.2982 & 0.7672 & 0.8736 & 0.0704 & no \\
Kin \& Relatedness & Unit of Individuality & 1.8320 & 0.0767 & 0.2300 & 0.4127 & no \\
Power \& Labor & Sex \& Reproduction & -0.9976 & 0.3203 & 0.4516 & -0.1689 & no \\
Power \& Labor & Unit of Individuality & 1.1416 & 0.2553 & 0.4516 & 0.1687 & no \\
Sex \& Reproduction & Unit of Individuality & 2.1273 & 0.0353 & 0.1586 & 0.3348 & no \\
\hline
\end{tabular}
\caption{Exploratory pairwise Welch tests on valid per-term sentence-context entropy, with Benjamini--Hochberg adjusted $p$-values over 15 comparisons and standardized effect sizes. Threshold flags use $q=0.05$; domain groups share terms and contexts, so the flags are exploratory (Supplemental Section \ref{sec:supplemental_infrastructure}). The omnibus ANOVA yields $F(5,350)=2.4761$, $p$-value 0.0319, and $\eta^2=0.0342$.}
\label{tab:pairwise_domain}
\end{table}

## CACE Scoring for Key Terms

Table \ref{tab:cace_full} presents full CACE evaluations for a representative set of entomological terms, comparing anthropomorphic labels with proposed functional alternatives.

\begin{table}[h]
\centering
\small
\begin{tabular}{|l|c|c|c|c|c|c|}
\hline
\textbf{Term} & \textbf{C} & \textbf{A} & \textbf{Cs} & \textbf{E} & \textbf{Mean} & \textbf{Extracted} \\
\hline
queen & 0.48 & 0.45 & 0.04 & 0.33 & 0.33 & yes \\
\textit{primary reproductive} & 1.00 & 1.00 & 0.50 & 0.00 & 0.62 & no \\
\hline
worker & 0.42 & 0.45 & 0.05 & 0.33 & 0.31 & yes \\
\textit{non-reproductive helper} & 1.00 & 1.00 & 0.50 & 0.00 & 0.62 & no \\
\hline
slave & 0.31 & 0.50 & 0.05 & 0.33 & 0.30 & yes \\
\textit{host worker} & 1.00 & 0.40 & 0.50 & 0.00 & 0.47 & no \\
\hline
caste & 0.36 & 1.00 & 0.06 & 0.33 & 0.44 & yes \\
\textit{task group} & 1.00 & 1.00 & 0.50 & 0.00 & 0.62 & no \\
\hline
soldier & 0.35 & 0.50 & 0.10 & 0.17 & 0.28 & yes \\
\textit{major worker} & 1.00 & 0.50 & 0.50 & 0.00 & 0.50 & no \\
\hline
colony & 0.47 & 1.00 & 0.03 & 0.33 & 0.46 & yes \\
haplodiploidy & 0.31 & 1.00 & 0.05 & 0.17 & 0.38 & yes \\
trophallaxis & 0.33 & 1.00 & 0.06 & 0.17 & 0.39 & yes \\
\hline
\end{tabular}
\caption{Heuristic representative-term CACE scores: C is Clarity, A Appropriateness, Cs Consistency, and E Evolvability; Mean weights them equally. Extracted indicates membership in the extracted vocabulary, not phrase presence anywhere in the source text. Unextracted alternatives use fallback conventions. Defaults and vocabulary penalties are not independently measured clarity, biological accuracy, or evidence of terminology-reform benefit.}
\label{tab:cace_full}
\end{table}

## Semantic Entropy Distribution

Table \ref{tab:entropy_distribution} describes raw sentence-context occupancy entropy across domains. The percentage column includes all usable estimates in its denominator, including terms whose context or occupied-cluster counts make the two-bit threshold unattainable. Comparisons of percentages therefore also reflect differences in which terms could cross the threshold.

\begin{table}[h]
\centering
\begin{tabular}{|l|c|c|c|}
\hline
\textbf{Domain} & \textbf{Mean $H$ (bits)} & \textbf{$H > 2$ bits (\%)} & \textbf{$N$} \\
\hline
Economics & 1.85 & 46.2 & 26 \\
Power \& Labor & 1.64 & 31.6 & 76 \\
Behavior \& Identity & 1.74 & 44.6 & 56 \\
Sex \& Reproduction & 1.73 & 43.8 & 64 \\
Unit of Individuality & 1.55 & 26.8 & 112 \\
Kin \& Relatedness & 1.76 & 45.5 & 22 \\
\hline
\textbf{Overall} & 1.67 & 36.2 & \textbf{356} \\
\hline
\end{tabular}
\caption{Sentence-context occupancy entropy $H(t)$ across Ento-Linguistic domains (Eq.~\ref{eq:semantic_entropy}). $N$ includes all usable estimates. The Overall row counts valid domain memberships, so a multi-domain term can contribute more than once. Both its mean and its $H>2$ percentage use that membership count.}
\label{tab:entropy_distribution}
\end{table}

## Interval Reporting

The statistics artifact reports per-term valid-entropy descriptives (means and standard deviations, with exclusions counted) and the inferential results in Table \ref{tab:pairwise_domain}; it does not compute domain-level confidence intervals, so per-domain ambiguity-score and context-variability intervals are not tabulated here. Exploratory numerical differences are summarized by the Welch $t$-tests and the omnibus ANOVA reported in Table \ref{tab:pairwise_domain}, with per-domain entropy descriptives in Table \ref{tab:entropy_distribution} and the summary in Figure \ref{fig:statistical_analysis}.

## Full-Text Parallel Layer

A complementary descriptive analysis was run over 6997 open
access full texts harvested from PubMed Central (PMC), after excluding
76 correction, erratum and retraction notices and retracted items
from 7073 stored records. The abstract corpus
remains the headline corpus of this study; the full-text layer is reported
here as a separate convenience sample with a higher extraction threshold. The analysis machinery is shared: the same
terminology extraction, domain assignment, semantic-entropy, and CACE
scoring implementations are applied to full texts (Figure
\ref{fig:fulltext_analysis}).

The layer comprises 44476595 tokens of running text, with a
per-document median of 5651 tokens. Table
\ref{tab:fulltext_domain} reports per-domain term counts and mean semantic
entropy over the full texts; 15 pairwise Welch
$t$-tests (Benjamini-Hochberg corrected, as in Table
\ref{tab:pairwise_domain}) accompany the omnibus one-way ANOVA on per-term
semantic entropy, $F = 7.7571$, $p$-value <0.0001.

Anthropomorphic framing over the same full texts is scored as the
proportion of domain-term occurrence contexts containing an anthropomorphic
framing marker, using the same patterns as the abstract layer: 0.0107
overall, with Economics at
0.0362 against
0.0073 for Unit of
Individuality and 0.0078
for Behavior \& Identity.

\begin{table}[h]
\centering
\begin{tabular}{|l|c|c|}
\hline
\textbf{Domain} & \textbf{Terms extracted} & \textbf{Mean $H$ (bits)} \\
\hline
Behavior \& Identity & 96 & 1.9706 \\
Economics & 35 & 1.7925 \\
Kin \& Relatedness & 24 & 1.9909 \\
Power \& Labor & 118 & 2.0170 \\
Sex \& Reproduction & 86 & 2.0321 \\
Unit of Individuality & 242 & 2.0250 \\
\hline
\end{tabular}
\caption{Per-domain terminology in the PMC full-text parallel layer: extracted-term counts and mean semantic entropy $H(t)$, computed over valid estimates with the same pipeline as the abstract layer; valid-estimate counts appear in Figure \ref{fig:fulltext_analysis}. Term extraction uses a higher minimum token frequency than the abstract layer because full texts are substantially longer.}
\label{tab:fulltext_domain}
\end{table}

## Discourse and Rhetorical Layer

A shared discourse stage counts rule-based markers of discourse patterns,
rhetorical strategies, argumentative structures, and persuasive techniques
in both layers. Texts shorter than 200
characters are excluded. The abstract pass therefore covers
7583 texts (16
excluded as too short; 100.0\% of the
eligible texts). The full-text pass covers 1400
of 6997 texts, a deterministic
20.0\% sample of eligible texts drawn to keep
the pass computationally bounded. Figure \ref{fig:discourse_comparison}
compares the two layers; panels spanning orders of magnitude use a symlog
frequency axis.

Discourse patterns occur 1278
times as hierarchical framing in the abstract layer against
1098 occurrences in the
full-text layer, with 1045 versus
1088 economic metaphors,
32 versus
52 anthropomorphic framings,
and 27 versus
22 scale-ambiguous constructions.

Rhetorical-strategy marker counts in the two layers are:
1578 anecdotal markers in the abstract
layer versus 9446 in full texts,
246 versus
30330 authority markers,
456 versus
1944 analogies, and
1148 versus
4204 generalizations.

The argumentative-structure pass identifies
1803 argumentative structures in the abstract
layer versus 1292 in the full-text sample.
Metaphorical-language markers occur
3830 times in the abstract layer
against 21140 occurrences in full
texts. All frequencies are raw marker counts. The layers differ in size
and sampling, so these counts are not prevalence comparisons.

\clearpage

## Statistical and Source-Layer Figures

Figures \ref{fig:statistical_analysis}--\ref{fig:arxiv_analysis} summarize the headline statistics, the PMC full-text layer, the cross-layer comparison, the discourse markers and the separate arXiv preprint layer.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth,height=0.78\textheight,keepaspectratio]{../output/figures/statistical_analysis.png}
\caption{Headline valid-entropy descriptives with nominal intervals, bias-corrected standardized differences, and exploratory ANOVA. Bar annotations report valid term counts; overlapping domain memberships and shared document contexts limit population inference.}
\label{fig:statistical_analysis}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth,height=0.78\textheight,keepaspectratio]{../output/figures/fulltext_analysis.png}
\caption{PMC full-text statistics for 6997 of 7073 stored records. The title filter excluded 76 editorial notices or retracted items. Extraction thresholds and context distributions differ from the abstract layer. Nominal intervals and multiplicity-adjusted threshold flags remain exploratory.}
\label{fig:fulltext_analysis}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth,height=0.78\textheight,keepaspectratio]{../output/figures/layer_comparison.png}
\caption{Mean valid context-cluster entropy in the abstract and PMC layers, with valid-term counts. This compares distinct convenience samples and extraction thresholds; it is not a matched robustness experiment or evidence of causal language effects.}
\label{fig:layer_comparison}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth,height=0.78\textheight,keepaspectratio]{../output/figures/discourse_comparison.png}
\caption{Lexical discourse, rhetorical and persuasive-pattern counts, with analyzed-text counts shown in the legend. PMC uses an explicitly bounded text sample. Raw frequencies depend on sample size and text length and must not be read as normalized prevalence or human-validated author intent.}
\label{fig:discourse_comparison}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth,height=0.78\textheight,keepaspectratio]{../output/figures/arxiv_analysis.png}
\caption{Separate arXiv preprint-layer descriptives and exploratory comparisons. Some groups have only one valid entropy estimate, for which intervals are omitted; very small groups and nearly zero within-group variance can yield large standardized differences without establishing generalizable effects.}
\label{fig:arxiv_analysis}
\end{figure}
