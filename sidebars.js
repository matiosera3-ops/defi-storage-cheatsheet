/** @type {import('@docusaurus/plugin-content-docs').SidebarsConfig} */
const sidebars = {
  docsSidebar: [
    'intro',
    'methodology',
    {
      type: 'category',
      label: 'Aave v3',
      items: ['aave-v3'],
    },
    {
      type: 'category',
      label: 'Uniswap v3',
      items: ['uniswap-v3'],
    },
  ],
};

module.exports = sidebars;
