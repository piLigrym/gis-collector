(function(){
	if(window.METEOGOVUA_INFORMER_CSS == undefined){
		let head = document.getElementsByTagName('head')[0];
		let link = document.createElement('link');
        link.href = 'https://www.meteo.gov.ua/_/informer.css?2024-01-09-1';
        link.rel = 'stylesheet';
        link.type = 'text/css';
        head.appendChild(link);
		window.METEOGOVUA_INFORMER_CSS = true;
	}
	
	let S = document.getElementsByTagName('script');
	S = new URL(S[S.length - 1].src);
	
	let I = {
		id : 'meteogovua_informer_'+Math.floor(Math.random() * (999 - 1)) + 1,
		size : S.searchParams.get('size') || '',
		img: S.searchParams.get('img') || 0,
		bgc: S.searchParams.get('bgc') || false,
		brc: S.searchParams.get('brc') || false,
		t1c: S.searchParams.get('t1c') || false,
		t2c: S.searchParams.get('t2c') || false
	};
	
	let CITY = 'Чернігів';
	CITY = CITY.length > 10 ? '<meteogovua-informer-header-longcity>'+CITY+'</meteogovua-informer-header-longcity>' : '<meteogovua-informer-header-city>'+CITY+'</meteogovua-informer-header-city>';
	
	document.write(''+
	'<meteogovua-informer id="'+I.id+'">'+
		'<meteogovua-informer-header>'+
			CITY+
			'<meteogovua-informer-header-dt title="16:40">01&nbsp;Грудня</meteogovua-informer-header-dt>'+
		'</meteogovua-informer-header>'+
		'<meteogovua-informer-cw>'+
			'<meteogovua-informer-cw-i title="Хмарно з проясненнями" style="background-image:url(https://www.meteo.gov.ua/_/img/69.png)"></meteogovua-informer-cw-i>'+
			'<meteogovua-informer-cw-t title="Температура">-1&deg;</meteogovua-informer-cw-t>'+
			'<meteogovua-informer-cw-p>'+
				'<meteogovua-informer-cw-p-d>'+
					'<meteogovua-informer-cw-p-d-vp title="Вологість повітря"></meteogovua-informer-cw-p-d-vp>52<meteogovua-informer-small>%</meteogovua-informer-small>'+
				'</meteogovua-informer-cw-p-d>'+
				'<meteogovua-informer-cw-p-d>'+
					'<meteogovua-informer-cw-p-d-at title="Атмосферний тиск"></meteogovua-informer-cw-p-d-at>768<meteogovua-informer-small>мм</meteogovua-informer-small>'+
				'</meteogovua-informer-cw-p-d>'+
				'<meteogovua-informer-cw-p-d>'+
					'<meteogovua-informer-cw-p-d-sv title="Вітер Західний" class="meteogovua-informer-wdW"></meteogovua-informer-cw-p-d-sv>2<meteogovua-informer-small>м/c</meteogovua-informer-small>'+
				'</meteogovua-informer-cw-p-d>'+
			'</meteogovua-informer-cw-p>'+
		'</meteogovua-informer-cw>'+
		
		'<meteogovua-informer-pr>'+
			'<meteogovua-informer-pr-d>'+
				'<meteogovua-informer-pr-d-dt>02.12</meteogovua-informer-pr-d-dt>'+
				'<meteogovua-informer-pr-d-icon title="мінлива хмарність без опадів" style="background-image:url(https://www.meteo.gov.ua/_/img/43.png)"></meteogovua-informer-pr-d-icon>'+
				'<meteogovua-informer-pr-d-t>-1&deg;</meteogovua-informer-pr-d-t>'+
			'</meteogovua-informer-pr-d>'+
			'<meteogovua-informer-pr-d>'+
				'<meteogovua-informer-pr-d-dt>03.12</meteogovua-informer-pr-d-dt>'+
				'<meteogovua-informer-pr-d-icon title="мінлива хмарність місцями невеликий мокрий сніг" style="background-image:url(https://www.meteo.gov.ua/_/img/27.png)"></meteogovua-informer-pr-d-icon>'+
				'<meteogovua-informer-pr-d-t>-3&deg;</meteogovua-informer-pr-d-t>'+
			'</meteogovua-informer-pr-d>'+
			'<meteogovua-informer-pr-d>'+
				'<meteogovua-informer-pr-d-dt>04.12</meteogovua-informer-pr-d-dt>'+
				'<meteogovua-informer-pr-d-icon title=" " style="background-image:url(https://www.meteo.gov.ua/_/img/{#IPD3#}.png)"></meteogovua-informer-pr-d-icon>'+
				'<meteogovua-informer-pr-d-t>{#TTD3#}&deg;</meteogovua-informer-pr-d-t>'+
			'</meteogovua-informer-pr-d>'+
		'</meteogovua-informer-pr>'+
		'<meteogovua-informer-footer onclick="top.location=\'https://www.meteo.gov.ua\'"></meteogovua-informer-footer>'+
		
	'</meteogovua-informer>'+
	'');
	if(I.size) document.getElementById(I.id).classList.add('meteogovua-informer-size-'+I.size);
	if(I.img) document.getElementById(I.id).style.setProperty('--meteogovua-informer-image-ua', 'url(https://www.meteo.gov.ua/_/ugmc-informer-'+I.img+'-ua.svg)');
	if(I.bgc) document.getElementById(I.id).style.setProperty('--meteogovua-informer-backround-color', I.bgc);
	if(I.brc) document.getElementById(I.id).style.setProperty('--meteogovua-informer-border-color', I.brc);
	if(I.t1c) document.getElementById(I.id).style.setProperty('--meteogovua-informer-text1-color', I.t1c);
	if(I.t2c) document.getElementById(I.id).style.setProperty('--meteogovua-informer-text2-color', I.t2c);
	
})(); 