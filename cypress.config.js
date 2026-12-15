const { defineConfig } = require("cypress");

module.exports = defineConfig({
  e2e: {
    baseUrl: "https://webapp-tp8-qa-aguirre-cabanilla.azurewebsites.net",

    setupNodeEvents(on, config) {},

    reporter: "junit",
    reporterOptions: {
      mochaFile: "cypress/results/test-results-[hash].xml",
      toConsole: true,
    },

    screenshotsFolder: "cypress/screenshots",
    videosFolder: "cypress/videos",
    video: true,
    chromeWebSecurity: false,
    defaultCommandTimeout: 15000,
    pageLoadTimeout: 60000,
  },

  retries: {
    runMode: 2,
    openMode: 0,
  },
});
