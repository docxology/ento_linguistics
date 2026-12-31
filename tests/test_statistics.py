"""Comprehensive tests for src/statistics.py to ensure 100% coverage."""

import importlib.util

import numpy as np
import pytest

from analysis.statistics import (
    DescriptiveStats,
    anova_test,
    benjamini_hochberg_correction,
    calculate_confidence_interval,
    calculate_correlation,
    calculate_descriptive_stats,
    cohens_d,
    fit_distribution,
    t_test,
)


class TestDescriptiveStats:
    """Test DescriptiveStats dataclass."""

    def test_stats_creation(self):
        """Test creating descriptive stats."""
        stats = DescriptiveStats(mean=1.0, std=0.5, median=1.0, min=0.0, max=2.0, q25=0.5, q75=1.5, count=10)
        assert stats.mean == 1.0
        assert stats.count == 10

    def test_to_dict(self):
        """Test converting to dictionary."""
        stats = DescriptiveStats(mean=1.0, std=0.5, median=1.0, min=0.0, max=2.0, q25=0.5, q75=1.5, count=10)
        stats_dict = stats.to_dict()
        assert stats_dict["mean"] == 1.0
        assert stats_dict["count"] == 10


class TestCalculateDescriptiveStats:
    """Test descriptive statistics calculation."""

    def test_basic_calculation(self):
        """Test basic descriptive stats calculation."""
        data = np.array([1, 2, 3, 4, 5])
        stats = calculate_descriptive_stats(data)
        assert stats.mean == 3.0
        assert stats.median == 3.0
        assert stats.min == 1.0
        assert stats.max == 5.0

    def test_2d_array(self):
        """Test with 2D array."""
        data = np.array([[1, 2], [3, 4], [5, 6]])
        stats = calculate_descriptive_stats(data)
        assert stats.count == 6


class TestTTest:
    """Test t-test functionality."""

    @pytest.mark.parametrize("alternative", ["two_sided", "GREATER", ""])
    @pytest.mark.parametrize("mode", ["singleton", "one", "welch", "pooled"])
    def test_invalid_alternative(self, mode: str, alternative: str) -> None:
        """Reject typos even when the sample is too short to compute t."""
        x = np.array([1.0]) if mode == "singleton" else np.array([1.0, 2.0, 5.0])
        y = np.array([2.0, 3.0, 4.0, 6.0]) if mode in ("welch", "pooled") else None
        with pytest.raises(ValueError, match="alternative"):
            t_test(x, y, alternative=alternative, equal_var=mode == "pooled")

    @pytest.mark.parametrize("alternative", ["two-sided", "greater", "less"])
    def test_valid_alternatives_match_scipy(self, alternative: str) -> None:
        """Check the actual tail probabilities under all three variance models."""
        from scipy.stats import ttest_1samp, ttest_ind

        x = np.array([1.0, 2.0, 5.0])
        y = np.array([2.0, 3.0, 4.0, 6.0])
        one = t_test(x, mu=2.0, alternative=alternative)
        assert one["p_value"] == pytest.approx(ttest_1samp(x, 2.0, alternative=alternative).pvalue)
        for pooled in (False, True):
            two = t_test(x, y, alternative=alternative, equal_var=pooled)
            expected = ttest_ind(x, y, equal_var=pooled, alternative=alternative)
            assert two["p_value"] == pytest.approx(expected.pvalue)

    def test_one_sample_test(self):
        """Test one-sample t-test with value assertions."""
        sample = np.array([1, 2, 3, 4, 5])
        result = t_test(sample, mu=3.0)
        assert "t_statistic" in result
        assert "p_value" in result
        assert "degrees_of_freedom" in result
        assert result["p_value"] > 0.5  # Mean equals mu, not significant
        assert result["degrees_of_freedom"] == 4  # n-1

    def test_one_sample_test_no_mu(self):
        """Test one-sample t-test with mu=None (line 83)."""
        sample = np.array([1, 2, 3, 4, 5])
        result = t_test(sample, sample2=None, mu=None)
        assert "t_statistic" in result
        assert "p_value" in result
        # mu should default to 0.0

    def test_two_sample_test(self):
        """Test two-sample t-test."""
        sample1 = np.array([1, 2, 3, 4, 5])
        sample2 = np.array([2, 3, 4, 5, 6])
        result = t_test(sample1, sample2)
        assert "t_statistic" in result
        assert "p_value" in result

    def test_identical_samples_high_pvalue(self):
        """Identical samples should produce p-value close to 1.0."""
        sample = np.array([3.0, 3.0, 3.0, 3.0, 3.0])
        result = t_test(sample, mu=3.0)
        # t-stat should be ~0, but std=0 causes nan; test with near-identical
        sample_near = np.array([3.0, 3.001, 2.999, 3.0, 3.0])
        result = t_test(sample_near, mu=3.0)
        assert result["p_value"] > 0.5  # Not significant at all

    def test_significant_difference_low_pvalue(self):
        """Strongly different samples should produce p-value < 0.05."""
        sample1 = np.array([1, 2, 3, 4, 5])
        sample2 = np.array([100, 101, 102, 103, 104])
        result = t_test(sample1, sample2)
        assert result["p_value"] < 0.05  # Significant difference

    def test_pvalue_not_hardcoded(self):
        """P-value must vary based on input data, not be constant 0.05."""
        result1 = t_test(np.array([1, 2, 3, 4, 5]), mu=3.0)
        result2 = t_test(np.array([1, 2, 3, 4, 5]), mu=100.0)
        assert result1["p_value"] != result2["p_value"]

    def test_one_sided_greater(self):
        """One-sided test (greater) should give half the two-sided p-value for positive t."""
        sample = np.array([10, 11, 12, 13, 14])
        r_two = t_test(sample, mu=5.0, alternative="two-sided")
        r_greater = t_test(sample, mu=5.0, alternative="greater")
        assert r_greater["p_value"] == pytest.approx(r_two["p_value"] / 2, abs=1e-6)

    def test_one_sided_less(self):
        """One-sided test (less) with sample mean > mu should give high p-value."""
        sample = np.array([10, 11, 12, 13, 14])
        result = t_test(sample, mu=5.0, alternative="less")
        assert result["p_value"] > 0.95  # Almost certainly not less


class TestCalculateCorrelation:
    """Test correlation calculation."""

    @pytest.mark.parametrize("sign", [-1, 1])
    @pytest.mark.parametrize("step", [1.0, 3.0])
    def test_pearson_two_pairs(self, sign: int, step: float) -> None:
        """For n=2, even a perfect r leaves zero residual degrees of freedom."""
        x = np.array([0.0, step])
        result = calculate_correlation(x, sign * x)
        assert result["correlation"] == pytest.approx(sign)
        assert np.isnan(result["p_value"])
        assert "at least 3" in result["warning"]

    @pytest.mark.parametrize("n", [0, 1])
    def test_pearson_too_few_pairs(self, n: int) -> None:
        x = np.arange(n)
        result = calculate_correlation(x, x)
        assert np.isnan(result["correlation"])
        assert np.isnan(result["p_value"])
        assert "at least 2" in result["warning"]

    @pytest.mark.parametrize("sign", [-1, 1])
    def test_pearson_perfect_with_residual_df(self, sign: int) -> None:
        x = np.array([-1.0, 0.0, 1.0])
        result = calculate_correlation(x, sign * x)
        assert result["correlation"] == pytest.approx(sign)
        assert result["p_value"] == pytest.approx(0.0)
        assert "warning" not in result

    def test_pearson_nonperfect_with_one_residual_df(self) -> None:
        """r=1/2 gives |t|=1/sqrt(3) and two-sided p=2/3 under t(1)."""
        result = calculate_correlation(np.array([0, 1, 2]), np.array([0, 2, 1]))
        assert result["correlation"] == pytest.approx(0.5)
        assert result["p_value"] == pytest.approx(2 / 3)

    def test_two_pairs_spearman_keeps_scipy_behavior(self) -> None:
        from scipy.stats import spearmanr

        x = np.array([0, 3])
        expected = spearmanr(x, -x)
        result = calculate_correlation(x, -x, method="spearman")
        assert result["method"] == "spearman"
        assert result["correlation"] == pytest.approx(expected.statistic)
        np.testing.assert_allclose(result["p_value"], expected.pvalue, equal_nan=True)

    def test_pearson_correlation(self):
        """Test Pearson correlation."""
        x = np.array([1, 2, 3, 4, 5])
        y = np.array([2, 4, 6, 8, 10])
        result = calculate_correlation(x, y, method="pearson")
        assert "correlation" in result
        assert result["method"] == "pearson"

    def test_perfect_correlation_pvalue_near_zero(self):
        """Perfect correlation should give p-value near 0."""
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        y = np.array([2.0, 4.0, 6.0, 8.0, 10.0])
        result = calculate_correlation(x, y, method="pearson")
        assert abs(result["correlation"] - 1.0) < 1e-10
        assert result["p_value"] < 0.01

    def test_no_correlation_high_pvalue(self):
        """Uncorrelated data should give high p-value."""
        np.random.seed(42)
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        y = np.array([5.0, 3.0, 7.0, 1.0, 8.0, 2.0, 6.0, 4.0])
        result = calculate_correlation(x, y, method="pearson")
        assert result["p_value"] > 0.05  # Not significant

    def test_pearson_pvalue_not_hardcoded(self):
        """Pearson p-value must vary based on data."""
        x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        r1 = calculate_correlation(x, x * 2, method="pearson")
        r2 = calculate_correlation(x, np.array([5.0, 3.0, 1.0, 4.0, 2.0]), method="pearson")
        assert r1["p_value"] != r2["p_value"]

    def test_spearman_correlation(self):
        """Test Spearman correlation with value assertions."""
        if importlib.util.find_spec("scipy") is None:
            pytest.skip("scipy not available")
        x = np.array([1, 2, 3, 4, 5])
        y = np.array([2, 4, 6, 8, 10])
        result = calculate_correlation(x, y, method="spearman")
        assert "correlation" in result
        assert "p_value" in result
        assert result["method"] == "spearman"
        assert result["correlation"] > 0.9  # Perfectly monotonic data
        assert result["p_value"] < 0.05  # Significant correlation

    def test_different_lengths(self):
        """Test error with different length arrays."""
        x = np.array([1, 2, 3])
        y = np.array([1, 2])
        with pytest.raises(ValueError):
            calculate_correlation(x, y)

    def test_invalid_method(self):
        """Test invalid method raises error."""
        x = np.array([1, 2, 3])
        y = np.array([1, 2, 3])
        with pytest.raises(ValueError):
            calculate_correlation(x, y, method="invalid")


class TestCalculateConfidenceInterval:
    """Test confidence interval calculation."""

    def test_basic_ci(self):
        """Test basic confidence interval."""
        data = np.array([1, 2, 3, 4, 5])
        ci = calculate_confidence_interval(data, confidence=0.95)
        assert len(ci) == 2
        assert ci[0] < ci[1]

    def test_ci_contains_mean(self):
        """Confidence interval must contain the sample mean."""
        data = np.array([10, 12, 14, 16, 18])
        ci = calculate_confidence_interval(data, confidence=0.95)
        mean = np.mean(data)
        assert ci[0] < mean < ci[1]

    def test_wider_ci_at_higher_confidence(self):
        """99% CI should be wider than 95% CI."""
        data = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        ci_95 = calculate_confidence_interval(data, confidence=0.95)
        ci_99 = calculate_confidence_interval(data, confidence=0.99)
        width_95 = ci_95[1] - ci_95[0]
        width_99 = ci_99[1] - ci_99[0]
        assert width_99 > width_95

    def test_ci_uses_t_distribution_not_z(self):
        """For small samples, t-distribution CI should be wider than z-based 1.96."""
        data = np.array([1.0, 2.0, 3.0, 4.0, 5.0])  # n=5
        ci = calculate_confidence_interval(data, confidence=0.95)
        mean = np.mean(data)
        std = np.std(data, ddof=1)
        n = len(data)
        # z-based margin (normal approximation)
        z_margin = 1.96 * (std / np.sqrt(n))
        actual_margin = mean - ci[0]
        # t-distribution margin should be larger for small n
        assert actual_margin > z_margin


class TestFitDistribution:
    """Test distribution fitting."""

    def test_normal_distribution(self):
        """Test fitting normal distribution."""
        data = np.random.normal(0, 1, 100)
        result = fit_distribution(data, distribution="normal")
        assert result["distribution"] == "normal"
        assert "mean" in result
        assert "std" in result

    def test_exponential_distribution(self):
        """Test fitting exponential distribution."""
        data = np.random.exponential(1.0, 100)
        result = fit_distribution(data, distribution="exponential")
        assert result["distribution"] == "exponential"
        assert "scale" in result

    def test_uniform_distribution(self):
        """Test fitting uniform distribution (line 213)."""
        data = np.random.uniform(0, 10, 100)
        result = fit_distribution(data, distribution="uniform")
        assert result["distribution"] == "uniform"
        assert "min" in result
        assert "max" in result

    def test_invalid_distribution(self):
        """Test invalid distribution raises error."""
        data = np.array([1, 2, 3, 4, 5])
        with pytest.raises(ValueError):
            fit_distribution(data, distribution="invalid")


class TestAnovaTest:
    """Test ANOVA test."""

    def test_basic_anova(self):
        """Test basic ANOVA test."""
        group1 = np.array([1, 2, 3, 4, 5])
        group2 = np.array([2, 3, 4, 5, 6])
        group3 = np.array([3, 4, 5, 6, 7])
        result = anova_test([group1, group2, group3])
        assert "f_statistic" in result
        assert "p_value" in result
        assert "df_between" in result
        assert "df_within" in result

    def test_identical_groups_high_pvalue(self):
        """Identical groups should give p-value close to 1.0."""
        group = np.array([3.0, 3.001, 2.999, 3.0, 3.0])
        result = anova_test([group, group.copy(), group.copy()])
        assert result["p_value"] > 0.9

    def test_very_different_groups_low_pvalue(self):
        """Very different groups should give p-value < 0.05."""
        group1 = np.array([1, 2, 3, 4, 5])
        group2 = np.array([100, 101, 102, 103, 104])
        group3 = np.array([200, 201, 202, 203, 204])
        result = anova_test([group1, group2, group3])
        assert result["p_value"] < 0.01

    def test_anova_pvalue_not_hardcoded(self):
        """ANOVA p-value must vary based on input data."""
        group1 = np.array([1, 2, 3, 4, 5])
        group2 = np.array([2, 3, 4, 5, 6])
        group3 = np.array([100, 101, 102, 103, 104])
        r1 = anova_test([group1, group2, group1.copy()])
        r2 = anova_test([group1, group2, group3])
        assert r1["p_value"] != r2["p_value"]


class TestBenjaminiHochbergCorrection:
    """Test Benjamini-Hochberg FDR correction."""

    def test_empty_input(self):
        """Empty p-value list returns empty structures."""
        result = benjamini_hochberg_correction([])
        assert result["adjusted_p_values"] == []
        assert result["rejected"] == []
        assert result["n_rejected"] == 0
        assert result["alpha_threshold"] == 0.0

    def test_basic_correction(self):
        """BH correction rejects small p-values and adjusts larger ones."""
        p_vals = [0.01, 0.04, 0.03, 0.2, 0.5]
        result = benjamini_hochberg_correction(p_vals, q=0.05)
        assert "adjusted_p_values" in result
        assert "rejected" in result
        assert "n_rejected" in result
        assert len(result["adjusted_p_values"]) == 5
        assert len(result["rejected"]) == 5
        # The smallest p-value (0.01) should be rejected
        assert result["rejected"][0] is True

    def test_all_rejected(self):
        """Very small p-values should all be rejected."""
        p_vals = [0.001, 0.002, 0.003]
        result = benjamini_hochberg_correction(p_vals, q=0.05)
        assert result["n_rejected"] == 3
        assert all(result["rejected"])

    def test_none_rejected(self):
        """Large p-values should not be rejected."""
        p_vals = [0.9, 0.8, 0.7]
        result = benjamini_hochberg_correction(p_vals, q=0.05)
        assert result["n_rejected"] == 0
        assert not any(result["rejected"])

    def test_adjusted_pvalues_bounded(self):
        """All adjusted p-values must be in [0, 1]."""
        p_vals = [0.001, 0.01, 0.05, 0.1, 0.3, 0.5, 0.8, 0.9]
        result = benjamini_hochberg_correction(p_vals, q=0.05)
        for adj_p in result["adjusted_p_values"]:
            assert 0.0 <= adj_p <= 1.0

    def test_adjusted_pvalues_monotone(self):
        """Adjusted p-values must be non-decreasing with rank."""
        p_vals = [0.005, 0.011, 0.022, 0.033, 0.044]
        result = benjamini_hochberg_correction(p_vals, q=0.05)
        # Sort by original index, then check that BH adjustments are sensible
        # (smaller raw p-values get smaller or equal adjusted p-values)
        adj = result["adjusted_p_values"]
        sorted_idx = sorted(range(len(p_vals)), key=lambda i: p_vals[i])
        sorted_adj = [adj[i] for i in sorted_idx]
        for i in range(len(sorted_adj) - 1):
            assert sorted_adj[i] <= sorted_adj[i + 1] + 1e-10  # monotone non-decreasing

    def test_single_pvalue(self):
        """Single p-value: adjusted equals original (capped at 1.0)."""
        result = benjamini_hochberg_correction([0.04], q=0.05)
        assert len(result["adjusted_p_values"]) == 1
        assert result["adjusted_p_values"][0] == pytest.approx(0.04, rel=1e-6)

    def test_result_order_preserved(self):
        """Output order must match input order, not rank order."""
        p_vals = [0.3, 0.01, 0.2]  # index 1 is the smallest
        result = benjamini_hochberg_correction(p_vals, q=0.05)
        assert len(result["adjusted_p_values"]) == len(p_vals)
        assert len(result["rejected"]) == len(p_vals)
        # Index 1 (p=0.01) should be rejected
        assert result["rejected"][1] is True


class TestTTestEdgeCases:
    """Edge case tests for t-test functionality."""

    def test_two_sample_zero_variance_different_means(self):
        """Two groups with zero variance but different means should not raise ZeroDivisionError."""
        sample1 = np.array([5.0, 5.0, 5.0])
        sample2 = np.array([3.0, 3.0, 3.0])
        result = t_test(sample1, sample2)
        # Should not crash; t_stat should be inf (means differ, pooled_std is 0)
        assert "t_statistic" in result
        assert "p_value" in result
        assert np.isinf(result["t_statistic"]) or result["t_statistic"] != 0.0

    def test_two_sample_zero_variance_identical_means(self):
        """Two identical groups with zero variance should give t_stat == 0."""
        sample1 = np.array([5.0, 5.0, 5.0])
        sample2 = np.array([5.0, 5.0, 5.0])
        result = t_test(sample1, sample2)
        assert result["t_statistic"] == 0.0
        # p-value should be 1.0 (no difference at all)
        assert result["p_value"] >= 0.99

    @pytest.mark.filterwarnings("ignore:Degrees of freedom <= 0:RuntimeWarning")
    @pytest.mark.filterwarnings("ignore:invalid value encountered:RuntimeWarning")
    def test_two_sample_single_element_group(self):
        """A group with sample size 1 should not crash (n-1 == 0 in Welch df)."""
        sample1 = np.array([10.0])
        sample2 = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        result = t_test(sample1, sample2)
        assert "t_statistic" in result
        assert "p_value" in result
        assert "degrees_of_freedom" in result

    def test_descriptive_stats_uses_sample_std(self):
        """DescriptiveStats.std must use ddof=1 (sample std), not ddof=0 (population std)."""
        data = np.array([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
        stats = calculate_descriptive_stats(data)
        expected_sample_std = float(np.std(data, ddof=1))
        population_std = float(np.std(data, ddof=0))
        assert stats.std == pytest.approx(expected_sample_std, rel=1e-10)
        # Ensure it's NOT the population std
        assert stats.std != pytest.approx(population_std, rel=1e-10)


class TestDegenerateInputFlags:
    """Constant inputs and n=1 must yield NaN plus an explicit flag."""

    def test_constant_input_correlation_nan_and_flagged(self):
        x = np.array([1.0, 1.0, 1.0])
        y = np.array([1.0, 2.0, 3.0])
        result = calculate_correlation(x, y)
        assert np.isnan(result["correlation"])
        assert np.isnan(result["p_value"])
        assert result["warning"] == "constant input; correlation undefined"

    def test_one_sample_n_one_nan_and_flagged(self):
        result = t_test(np.array([5.0]))
        assert np.isnan(result["t_statistic"])
        assert np.isnan(result["p_value"])
        assert "warning" in result


class TestCohensD:
    """Pooled-SD Cohen's d with Hedges-style small-sample correction."""

    def test_known_value_uncorrected(self) -> None:
        """Exact d on deterministic arrays with unit pooled variance."""
        x = np.array([4.0, 5.0, 6.0])
        y = np.array([1.0, 2.0, 3.0])
        # means differ by 3; each sample has variance 1 (ddof=1);
        # pooled SD = 1 → d = 3.0
        assert cohens_d(x, y, correction=False) == pytest.approx(3.0)

    def test_known_value_corrected(self) -> None:
        """Hedges correction J = 1 - 3/(4n - 9) applied to d."""
        x = np.array([4.0, 5.0, 6.0])
        y = np.array([1.0, 2.0, 3.0])
        n = len(x) + len(y)
        J = 1.0 - 3.0 / (4.0 * n - 9.0)
        assert cohens_d(x, y, correction=True) == pytest.approx(3.0 * J)

    @pytest.mark.parametrize("target_d", [0.2, 0.5, 0.8])
    def test_standard_effect_sizes(self, target_d: float) -> None:
        """Small/medium/large benchmarks recovered exactly (no randomness).

        Two-point symmetric samples x = [a + s, a - s] have variance
        2*s^2 (ddof=1), so offsets of 1/sqrt(2) give pooled SD exactly 1
        and d equals the mean difference exactly.
        """
        s = 1.0 / np.sqrt(2.0)
        x = np.array([target_d / 2.0 + s, target_d / 2.0 - s])
        y = np.array([-target_d / 2.0 + s, -target_d / 2.0 - s])
        assert cohens_d(x, y, correction=False) == pytest.approx(target_d)

    def test_correction_negligible_for_large_samples(self) -> None:
        """J -> 1: corrected and uncorrected converge for large n."""
        x = np.linspace(0.0, 1.0, 500)
        y = np.linspace(0.5, 1.5, 500)
        uncorrected = cohens_d(x, y, correction=False)
        corrected = cohens_d(x, y, correction=True)
        assert corrected == pytest.approx(uncorrected, rel=1e-3)
        assert abs(corrected) < abs(uncorrected)  # correction shrinks d

    def test_zero_pooled_sd_returns_zero(self) -> None:
        """Constant samples → undefined effect size, guarded to 0.0."""
        assert cohens_d(np.array([1.0, 1.0, 1.0]), np.array([2.0, 2.0, 2.0])) == 0.0
        assert cohens_d(np.array([1.0, 1.0, 1.0]), np.array([2.0, 2.0, 2.0]), correction=False) == 0.0

    def test_sign_follows_mean_difference(self) -> None:
        """d is negative when the first sample has the smaller mean."""
        x = np.array([1.0, 2.0, 3.0])
        y = np.array([4.0, 5.0, 6.0])
        assert cohens_d(x, y, correction=False) == pytest.approx(-3.0)

    def test_unequal_group_sizes(self) -> None:
        """Pooled SD weights groups by their degrees of freedom."""
        x = np.array([1.0, 2.0, 3.0])  # var = 1, n = 3
        y = np.array([10.0, 12.0, 14.0, 16.0])  # var = 6.666..., n = 4
        expected_pooled_sd = np.sqrt((2 * 1.0 + 3 * (20.0 / 3.0)) / (3 + 4 - 2))
        expected_d = (2.0 - 13.0) / expected_pooled_sd
        assert cohens_d(x, y, correction=False) == pytest.approx(expected_d)

    def test_empty_sample_raises(self) -> None:
        """Empty inputs are a caller error, not a silent 0.0."""
        with pytest.raises(ValueError):
            cohens_d(np.array([]), np.array([1.0, 2.0]))
        with pytest.raises(ValueError):
            cohens_d(np.array([1.0]), np.array([]))


class TestTTestEqualVar:
    """Student (pooled) vs Welch (default) two-sample t-test variants."""

    def test_default_is_welch(self) -> None:
        """Default df follows Welch–Satterthwaite, not n1 + n2 - 2."""
        x = np.array([1.0, 2.0, 3.0, 30.0])
        y = np.array([10.0, 10.1, 10.2, 10.3])
        result = t_test(x, y)
        assert result["degrees_of_freedom"] != pytest.approx(len(x) + len(y) - 2)
        assert result["degrees_of_freedom"] < len(x) + len(y) - 2

    def test_equal_var_matches_scipy_pooled(self) -> None:
        """equal_var=True reproduces scipy's Student two-sample t-test."""
        from scipy.stats import ttest_ind

        x = np.array([2.1, 3.4, 2.9, 3.8, 3.2, 4.0])
        y = np.array([5.3, 4.8, 5.9, 6.1, 5.0])
        expected = ttest_ind(x, y, equal_var=True)
        result = t_test(x, y, equal_var=True)
        assert result["t_statistic"] == pytest.approx(expected.statistic)
        assert result["p_value"] == pytest.approx(expected.pvalue)
        assert result["degrees_of_freedom"] == pytest.approx(len(x) + len(y) - 2)

    def test_welch_matches_scipy_unequal(self) -> None:
        """Default path reproduces scipy's Welch t-test."""
        from scipy.stats import ttest_ind

        x = np.array([2.1, 3.4, 2.9, 3.8, 3.2, 4.0])
        y = np.array([5.3, 4.8, 5.9, 6.1, 5.0])
        expected = ttest_ind(x, y, equal_var=False)
        result = t_test(x, y)
        assert result["t_statistic"] == pytest.approx(expected.statistic)
        assert result["p_value"] == pytest.approx(expected.pvalue)

    def test_equal_var_and_welch_agree_on_equal_variance(self) -> None:
        """With equal variances and equal n, both variants coincide."""
        x = np.array([1.0, 2.0, 3.0, 4.0])
        y = np.array([3.0, 4.0, 5.0, 6.0])
        r_pooled = t_test(x, y, equal_var=True)
        r_welch = t_test(x, y, equal_var=False)
        assert r_pooled["t_statistic"] == pytest.approx(r_welch["t_statistic"])
        assert r_pooled["degrees_of_freedom"] == pytest.approx(r_welch["degrees_of_freedom"])
