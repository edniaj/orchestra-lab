import {writeFileSync} from 'node:fs';
import {checkout,sha} from './source.mjs';
const {files,counts}=checkout(process.argv[2]);
const corpus=JSON.stringify({files:[...files],counts});
writeFileSync(process.argv[3],corpus,{flag:'wx'});
console.log(sha(corpus),counts);
