const keyto = require('@trust/keyto')

let privateKey = '5ac7ad022d1883ab17ffce80d84d9bf76bc493309f0fb01b40c3189fb4083581'
let keyJwk = keyto.from(privateKey, 'blk').toJwk('public')
console.log(keyJwk)