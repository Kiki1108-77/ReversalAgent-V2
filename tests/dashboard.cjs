// Exercise all offline views without a browser or network.
const fs=require('fs'),vm=require('vm');
const html=fs.readFileSync('dashboard/index.html','utf8');
const src=html.split('<script>')[1].split('</script>')[0];
const nodes={};
const scope={document:{getElementById:id=>nodes[id]??={scrollIntoView(){}},querySelectorAll:()=>[]},console};
scope.window=scope;
vm.createContext(scope);
vm.runInContext(src,scope);
vm.runInContext("for(const k of Object.keys(titles)){choose(k);for(let i=0;i<names.length;i++){view(i);if(!$('app').innerHTML||$('app').innerHTML.includes('undefined'))throw new Error(k+i);if(i===3){for(let v of Object.keys(label).slice(0,-1)){vs=v;render();showRow(0)}}} for(let j=0;j<6;j++){step=j;view(1)}}",scope);
console.log('All view combinations rendered');
