"""Bounded, read-only exports of cryptographically bound TRAIN_CAPSULE_INTERNAL receipts.

No custody keys, dataset rows, holdout access, gate mutations or automatic approvals.
Never treat an exported rendering as an independent scientific validation.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

from xtrust.application.analysis_presentation import presentation

ALLOWED = frozenset({'csv', 'svg', 'png', 'pdf'})
MAX_EXPORT_BYTES = 12_000_000


def verified_view(receipt):
    """Preserve the original engine's integrity validation before making any artifact."""
    v = presentation(receipt)
    if not isinstance(v.get('sha256'), str) or len(v['sha256']) != 64:
        raise ValueError('Invalid receipt identity')
    return v


def table_text(receipt, *, visible_limit=200):
    view = verified_view(receipt)
    if type(visible_limit) is not int or not 1 <= visible_limit <= 200:
        raise ValueError('Invalid row limit')
    buffer = io.StringIO(newline='')
    writer = csv.writer(buffer, lineterminator='\r\n')
    writer.writerow(('Scientific metric', 'Verified value'))
    for row in view['rows'][:visible_limit]:
        # Prevent spreadsheet formula interpretation of arbitrary string values.
        def cell(value):
            value = str(value).replace('\x00', '')
            return "'" + value if value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')) else value
        writer.writerow((cell(row['label']), cell(row['value'])))
    return buffer.getvalue()


def _plot(view):
    from matplotlib.figure import Figure
    fig = Figure(figsize=(9.1, 5.3), dpi=150, facecolor='white')
    extra = int(bool(view.get('boxplot'))) + 2 * int(bool(view.get('density'))) + int(bool(view.get('pp')))
    fig.set_size_inches(9.1, 5.3 + 2.5*extra)
    ax = fig.add_subplot(1+extra,1,1)
    from matplotlib.ticker import AutoMinorLocator, ScalarFormatter
    ax.xaxis.set_major_formatter(ScalarFormatter(useMathText=True))
    ax.yaxis.set_major_formatter(ScalarFormatter(useMathText=True))
    if view['matrix']:
        image = ax.imshow(view['matrix'], cmap='coolwarm', vmin=-1, vmax=1)
        labels = view['labels']
        ax.set_xticks(range(len(labels)), labels=labels, rotation=45, ha='right', fontsize=8)
        ax.set_yticks(range(len(labels)), labels=labels, fontsize=8)
        fig.colorbar(image, ax=ax, shrink=.72, label='Correlation coefficient')
    elif view['points']:
        x = [p['x'] for p in view['points']]
        y = [p['y'] for p in view['points']]
        plot_name = view.get('feature_label') or view['method'].replace('_',' ')
        if view['style'] == 'scatter':
            ax.scatter(x, y, s=17, label=plot_name)
        elif view['style'] == 'bar':
            ax.bar(x, y, width=[b-a for a,b in zip(view['histogram_edges'],view['histogram_edges'][1:])] if view.get('histogram_edges') else .7, label=plot_name)
        else:
            ax.plot(x, y, linewidth=1.6, label=plot_name)
        if view.get('category_labels'):
            labels=view['category_labels']
            stride=max(1,(len(labels)+19)//20)
            ax.set_xticks(x[::stride], labels=labels[::stride], rotation=45, ha='right', fontsize=8)
        ax.legend(loc='best', framealpha=.85, fontsize=8)
        ax.set_xlabel(view['xlabel'])
        ax.set_ylabel(view['ylabel'])
        ax.grid(alpha=.19, which='major')
        if not view.get('category_labels'):
            ax.xaxis.set_minor_locator(AutoMinorLocator(2))
        ax.yaxis.set_minor_locator(AutoMinorLocator(2))
        ax.grid(alpha=.07, which='minor')
    else:
        ax.axis('off')
        ax.text(.5, .5, 'No verified plot available for this method', ha='center', va='center', transform=ax.transAxes)
    ax.set_title(view['plot_title'] + ' — Train-only analysis')
    if view.get('boxplot'):
        b=view['boxplot']; bx=fig.add_subplot(1+extra,1,2)
        bx.bxp([dict(med=b['median'],q1=b['q1'],q3=b['q3'],whislo=b['low'],whishi=b['high'],fliers=[])], vert=False, showfliers=False)
        bx.set_yticks([]); bx.set_xlabel(view['xlabel'])
        bx.set_title(f"Tukey box plot — {b['outlier_count']} outliers (count only)")
    if view.get('density'):
        dx=fig.add_subplot(1+extra,1,2+int(bool(view.get('boxplot'))))
        dx.plot([p['x'] for p in view['density']],[p['y'] for p in view['density']]); dx.set(xlabel=view['feature_label'],ylabel='Density',title='Gaussian KDE (Scott bandwidth)')
        vx=fig.add_subplot(1+extra,1,3+int(bool(view.get('boxplot'))))
        values=[p['x'] for p in view['density']]; widths=[p['y'] for p in view['density']]
        vx.fill_betweenx(values, [-v for v in widths], widths, alpha=.55)
        vx.set(xticks=[], ylabel=view['feature_label'], title='Violin plot — mirrored Gaussian KDE')
    if view.get('pp'):
        px=fig.add_subplot(1+extra,1,1+extra)
        px.scatter([p['x'] for p in view['pp']],[p['y'] for p in view['pp']],s=12); px.plot([0,1],[0,1],linestyle='--'); px.set(xlabel='Fitted normal probability',ylabel='Empirical plotting position',title='Normal P-P (descriptive)')
    if view.get('plot_downsampled'):
        ax.text(.99,.01, f'Displayed {len(view["points"])} / {view["original_plot_points"]} points',ha='right',va='bottom',transform=ax.transAxes,fontsize=7)
    fig.text(.02, .02, 'Receipt SHA-256: ' + view['sha256'], fontsize=7)
    fig.tight_layout(rect=(0, .05, 1, 1))
    return fig


def render(receipt, fmt, *, dpi=300):
    if type(dpi) is not int or dpi not in (150, 300, 600):
        raise ValueError('Unsupported export resolution')
    if fmt not in ALLOWED - {'csv'}:
        raise ValueError('Unsupported scientific rendering format')
    view = verified_view(receipt)
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.backends.backend_pdf import PdfPages
    fig = _plot(view)
    FigureCanvasAgg(fig)
    output = io.BytesIO()
    if fmt == 'pdf':
        # Multi-page result; every visible metric is represented in the appendix.
        with PdfPages(output, metadata={'Title': 'X-TRUST — Verified Train-only Scientific Report',
                                        'Author': 'X-TRUST', 'Subject': view['sha256']}) as pdf:
            from matplotlib.figure import Figure
            import textwrap

            def report_page(title, lines):
                page = Figure(figsize=(8.27, 11.69), dpi=110, facecolor='white')
                FigureCanvasAgg(page)
                ax = page.add_axes((.08, .08, .84, .84)); ax.axis('off')
                ax.text(0, 1, title, va='top', ha='left', transform=ax.transAxes,
                        fontsize=16, weight='bold', color='#17304b')
                # Keep text bounded; callers split content across multiple pages.
                ax.text(0, .94, '\n'.join(lines), va='top', ha='left', transform=ax.transAxes,
                        fontsize=9, linespacing=1.35, family='DejaVu Sans')
                page.text(.08, .035, 'TRAIN ONLY  •  Receipt ' + view['sha256'][:24] + '  •  No G01–G07 approval',
                          fontsize=8, color='#526a7b')
                pdf.savefig(page)

            introduction = [
                'Scope: TRAIN_CAPSULE_INTERNAL — research analysis, not a final evaluation',
                'Method: ' + view['method'],
                'Train observations: ' + str(view['train_rows']),
                'Complete cases: ' + str(view['complete_cases']),
                '', 'Full receipt SHA-256:', view['sha256'], '',
                'Scientific interpretation / limitations:',
            ]
            for advice in view['advice'] + view.get('advisor_details', []):
                introduction.extend(textwrap.wrap(str(advice), width=90) or [''])
                introduction.append('')
            if len(introduction) > 50:
                report_page('X-TRUST | Scientific Analysis', introduction[:50])
                for offset in range(50, len(introduction), 52):
                    report_page('Interpretation (continued)', introduction[offset:offset+52])
            else:
                report_page('X-TRUST | Scientific Analysis', introduction)
            pdf.savefig(fig)
            entries=[]
            for row in view['rows']:
                entries.extend(textwrap.wrap(f"{row['label']}: {row['value']}", width=96) or [''])
            if not entries: entries = ['No scalar metrics returned.']
            for offset in range(0, len(entries), 51):
                report_page('Verified Metric Appendix', entries[offset:offset+51])
    else:
        fig.savefig(output, format=fmt, dpi=dpi, metadata={'Description': 'Verified TRAIN_CAPSULE_INTERNAL receipt ' + view['sha256']})
    data = output.getvalue()
    if not 0 < len(data) <= MAX_EXPORT_BYTES:
        raise ValueError('Export exceeds bounded artifact budget')
    return data


def save_new(path, receipt, fmt, *, dpi=300):
    """Create-only write: prevents destructive overwrites or accidental data disclosure."""
    if fmt not in ALLOWED or not isinstance(path, (str, Path)):
        raise ValueError('Invalid export request')
    destination = Path(path)
    if destination.suffix.lower() != '.' + fmt or destination.name in ('', '.', '..'):
        raise ValueError('Export filename must match format')
    content = (table_text(receipt).encode('utf-8-sig') if fmt == 'csv' else render(receipt, fmt, dpi=dpi))
    if len(content) > MAX_EXPORT_BYTES: raise ValueError('Export budget exceeded')
    with destination.open('xb') as out:
        out.write(content)
    return destination
