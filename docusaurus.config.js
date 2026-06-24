// @ts-check
const {themes: prismThemes} = require('prism-react-renderer');

/** @type {import('@docusaurus/types').Config} */
const config = {
  title: 'DeFi Storage Cheatsheet',
  tagline: 'Verified EVM storage slots for Aave v3 & Uniswap v3 — read state without gas, without full ABIs.',
  favicon: 'img/favicon.ico',

  url: 'https://matiosera3-ops.github.io',
  baseUrl: '/defi-storage-cheatsheet/',

  organizationName: 'matiosera3-ops',
  projectName: 'defi-storage-cheatsheet',
  deploymentBranch: 'gh-pages',
  trailingSlash: false,

  onBrokenLinks: 'warn',
  onBrokenMarkdownLinks: 'warn',

  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  presets: [
    [
      'classic',
      /** @type {import('@docusaurus/preset-classic').Options} */
      ({
        docs: {
          routeBasePath: '/',
          sidebarPath: require.resolve('./sidebars.js'),
          editUrl:
            'https://github.com/matiosera3-ops/defi-storage-cheatsheet/edit/main/',
        },
        blog: false,
        theme: {
          customCss: require.resolve('./src/css/custom.css'),
        },
      }),
    ],
  ],

  themeConfig:
    /** @type {import('@docusaurus/preset-classic').ThemeConfig} */
    ({
      navbar: {
        title: 'DeFi Storage Cheatsheet',
        items: [
          {
            type: 'doc',
            docId: 'intro',
            position: 'left',
            label: 'Docs',
          },
          {
            href: 'https://github.com/matiosera3-ops/defi-storage-cheatsheet',
            label: 'GitHub',
            position: 'right',
          },
          {
            href: 'https://github.com/matiosera3-ops/defi-mcp',
            label: 'defi-mcp',
            position: 'right',
          },
        ],
      },
      footer: {
        style: 'dark',
        links: [
          {
            title: 'Docs',
            items: [
              {label: 'Aave v3', to: '/aave-v3'},
              {label: 'Uniswap v3', to: '/uniswap-v3'},
            ],
          },
          {
            title: 'More',
            items: [
              {label: 'defi-mcp', href: 'https://github.com/matiosera3-ops/defi-mcp'},
              {label: 'GitHub', href: 'https://github.com/matiosera3-ops/defi-storage-cheatsheet'},
            ],
          },
        ],
        copyright: `Copyright © ${new Date().getFullYear()} — MIT Licensed.`,
      },
      prism: {
        theme: prismThemes.github,
        darkTheme: prismThemes.dracula,
        additionalLanguages: ['python', 'solidity'],
      },
    }),
};

module.exports = config;
