export const pdfFitBlockEnd = (
  start: number,
  pageEnd: number,
  block: { top: number; bottom: number },
  maxLead: number,
  strictFit = false
) =>
  (strictFit && block.bottom <= pageEnd) ||
  block.top - start <= (strictFit ? 1 : maxLead)
    ? block.bottom
    : block.top

export const groupStatisticsAndTrendsForPdf = (root: HTMLElement) => {
  const statistics = root.querySelector<HTMLElement>(
    '.pdf-market-statistics-section'
  )
  const trends = root.querySelector<HTMLElement>('.pdf-market-trends-section')
  if (!statistics || !trends || statistics.nextElementSibling !== trends) {
    throw new Error('Unable to group market statistics and trends for PDF')
  }
  const group = root.ownerDocument.createElement('div')
  group.className = 'pdf-fit-page'
  statistics.before(group)
  group.append(statistics, trends)
}

export const reorderReportTablesForPdf = (root: HTMLElement) => {
  const classifications = root.querySelector<HTMLElement>(
    '.pdf-classifications-section'
  )
  const detailedReports = root.querySelector<HTMLElement>(
    '.pdf-detailed-reports-section'
  )
  const quarterly = root.querySelector<HTMLElement>(
    '[data-pdf-table="quarterly"]'
  )
  const annual = root.querySelector<HTMLElement>('[data-pdf-table="annual"]')
  const monthly = root.querySelector<HTMLElement>('[data-pdf-table="monthly"]')
  if (
    !classifications ||
    !detailedReports ||
    !quarterly ||
    !annual ||
    !monthly
  ) {
    throw new Error('Unable to order market report tables for PDF')
  }
  const group = root.ownerDocument.createElement('div')
  group.className = 'pdf-fit-page'
  quarterly.classList.remove('pdf-fit-page')
  annual.classList.remove('pdf-fit-page')
  group.append(quarterly, annual)
  classifications.before(group)
  classifications.classList.add('pdf-landscape')
  monthly.classList.remove('pdf-landscape', 'pdf-fit-page')
  monthly.style.padding = '0 24px'
  classifications.append(monthly)
  detailedReports.style.display = 'none'
}
