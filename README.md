# LoanEase

LoanEase is a React and Vite frontend prototype for exploring loan products, checking an indicative EMI and eligibility estimate, and completing a guided loan application form. This checkout contains frontend demos only: there is no connected Flask API, PostgreSQL database, or lender integration. Form submissions do not create server-side accounts or loan applications.

## Current functionality

- Browse loan categories, informational pages, FAQs, partner information, and contact details.
- Use the EMI and eligibility calculators. Their estimates use illustrative assumptions in `src/lib/finance.js`; they are not lending decisions.
- Complete the six-step application form. The browser validates required fields, contact formats, numeric ranges, file names and sizes, and consent. Selected documents remain on the device and are not uploaded.
- Submit a demo application. The browser generates a reference and saves only that reference, loan type, and date in `localStorage`. Applicant and financial form values are not stored by the application.
- View locally recorded demo references on the tracking page. The displayed milestones are illustrative; there is no live status service.
- Use the login/register form for client-side input validation only. Authentication, account creation, logout, protected routes, and authenticated API access are not connected.

The current source does not implement DOB or minimum-age validation, backend employment-type mapping, API submission, server-generated application numbers, or database persistence. The requested Flask port 5001, Vite API proxy, and reloader configuration are also absent. This repository contains no backend test suite or database audit evidence; the stated PostgreSQL table relationships and six-record observation cannot be confirmed from this checkout. No database was accessed or changed for this documentation.

## Requirements

- Node.js and npm compatible with the Vite version in `package.json`.
- No Python environment or database is needed for this frontend prototype.

## Install and run

From the repository root:

```sh
npm install
npm run dev
```

Vite prints the local development URL in the terminal. This project has no `.env` configuration or backend service to start.

## Checks

```sh
npm run lint
npm run build
```

There is no `test` script or automated test suite configured in `package.json`.

## Project layout

```text
.
├── public/             Static logo and hero artwork
├── src/
│   ├── components/     Shared UI and calculator/marketing components
│   ├── lib/            Loan data, finance calculations, browser demo storage
│   ├── pages/          Home, application, login, tracking, and info pages
│   ├── styles/         Global, page, and navigation stylesheets
│   ├── App.jsx         Routes and shared page shell
│   └── main.jsx        React entry point
├── loan-website/       Separate nested Vite frontend project
├── package.json        Root frontend scripts and dependencies
└── vite.config.js      Root Vite configuration (no API proxy)
```

The nested `loan-website/` directory has its own `package.json` and is a separate frontend project; the commands above target the root LoanEase application.

## Security and data

Do not enter real personal, financial, or document data in this prototype. Browser storage is local to the current browser and is not a secure backend. Never commit real environment files, credentials, database dumps, or customer data.
