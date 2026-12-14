"""Build-time quality dashboard page embedded in SEooC documentation."""

load("//quality/clang_tidy:linters.bzl", "clang_tidy_aspect")

def _coverage_transition_impl(_settings, attr):
    return {
        "//command_line_option:collect_code_coverage": True,
        "//command_line_option:instrumentation_filter": attr.instrumentation_filter,
    }

_coverage_transition = transition(
    implementation = _coverage_transition_impl,
    inputs = [],
    outputs = [
        "//command_line_option:collect_code_coverage",
        "//command_line_option:instrumentation_filter",
    ],
)

def _quality_dashboard_page_impl(ctx):
    lcov = ctx.actions.declare_file(ctx.label.name + "/coverage.dat")
    coverage_args = ctx.actions.args()
    coverage_args.add("--output", lcov)
    gcno_files = []
    sources = []
    test_tools = []
    for test in ctx.attr.tests:
        coverage_args.add("--test", test[DefaultInfo].files_to_run.executable)
        test_tools.append(test[DefaultInfo].files_to_run)
        if InstrumentedFilesInfo in test:
            info = test[InstrumentedFilesInfo]
            gcno_files.append(info.metadata_files)
            sources.append(info.instrumented_files)
    gcno = depset(transitive = gcno_files)
    instrumented = depset(transitive = sources)
    coverage_args.add_all(gcno, before_each = "--gcno", map_each = _gcno_path)
    coverage_args.add_all(instrumented, before_each = "--source")
    ctx.actions.run(
        executable = ctx.executable._collect_coverage,
        arguments = [coverage_args],
        inputs = depset(transitive = [gcno, instrumented]),
        tools = test_tools,
        outputs = [lcov],
        mnemonic = "QualityCoverage",
        progress_message = "Collecting coverage for %{label}",
    )

    reports_dir = ctx.label.name + "/clang_tidy"
    reports = []
    for target in ctx.attr.lint_targets:
        outputs = target[OutputGroupInfo].rules_lint_human.to_list()
        exit_codes = {f.path: f for f in outputs if f.basename.endswith(".exit_code")}
        for out in outputs:
            if out.basename.endswith(".exit_code"):
                continue
            index = len(reports)
            name = "{}/{}.AspectRulesLintClangTidy.out".format(reports_dir, index)
            copy = ctx.actions.declare_file(name)
            ctx.actions.symlink(output = copy, target_file = out)
            reports.append(copy)

            # Keep the exit code next to its report so a failed run is never shown as clean.
            exit_code = exit_codes.get(out.path + ".exit_code")
            if exit_code:
                exit_copy = ctx.actions.declare_file(name + ".exit_code")
                ctx.actions.symlink(output = exit_copy, target_file = exit_code)
                reports.append(exit_copy)

    html = ctx.actions.declare_file(ctx.label.name + "/dashboard.html")
    history = ctx.actions.declare_file(ctx.label.name + "/quality_history.json")
    rst = ctx.actions.declare_file(ctx.label.name + "/" + ctx.file.template.basename)
    args = ctx.actions.args()
    args.add("--csv", ctx.label.name + "/codeql-results-unavailable.csv")
    args.add("--clang-tidy-dir", html.dirname + "/clang_tidy")
    args.add("--lcov", lcov)
    args.add("--html", html)
    args.add("--history", history)
    args.add("--rst-template", ctx.file.template)
    args.add("--rst", rst)
    ctx.actions.run(
        executable = ctx.executable._generator,
        arguments = [args],
        inputs = [lcov, ctx.file.template] + reports,
        outputs = [html, history, rst],
        mnemonic = "QualityDashboard",
        progress_message = "Generating quality dashboard %{label}",
    )
    return [DefaultInfo(files = depset([rst]))]

def _gcno_path(file):
    return file.path if file.extension == "gcno" else None

quality_dashboard_page = rule(
    implementation = _quality_dashboard_page_impl,
    doc = "Generates an RST page embedding the coverage and Clang-Tidy dashboard.",
    attrs = {
        "template": attr.label(allow_single_file = [".rst"], mandatory = True),
        "tests": attr.label_list(cfg = _coverage_transition, mandatory = True),
        "lint_targets": attr.label_list(aspects = [clang_tidy_aspect]),
        "instrumentation_filter": attr.string(mandatory = True),
        "_collect_coverage": attr.label(
            default = "//quality/dashboard:collect_coverage",
            executable = True,
            cfg = "exec",
        ),
        "_generator": attr.label(
            default = "//quality/dashboard:generate_dashboard",
            executable = True,
            cfg = "exec",
        ),
    },
)
