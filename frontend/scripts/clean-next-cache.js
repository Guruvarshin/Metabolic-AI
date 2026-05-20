const fs = require('fs')
const path = require('path')

const projectRoot = process.cwd()
const nextDir = path.resolve(projectRoot, '.next')
const expectedRoot = path.resolve(projectRoot)

if (!nextDir.startsWith(expectedRoot + path.sep)) {
  throw new Error(`Refusing to clean unexpected path: ${nextDir}`)
}

fs.rmSync(nextDir, { recursive: true, force: true })
console.log(`Cleaned ${path.relative(projectRoot, nextDir)}`)
