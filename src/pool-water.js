function createPoolWater(width,depth,cycles,resolution){
  const shader={
    name:'FenixPoolWater',
    uniforms:{
      tDiffuse:{value:null},textureMatrix:{value:null},color:{value:null},
      waves:{value:null},clock:{value:0},planarReflection:{value:0},
      dims:{value:new T.Vector2(width,depth)},sunRay:{value:new T.Vector3()}
    },
    vertexShader:`
      uniform mat4 textureMatrix;
      varying vec2 waterUV;
      varying vec3 worldPoint;
      varying vec4 reflectionUV;
      void main(){
        waterUV=uv;
        worldPoint=(modelMatrix*vec4(position,1.0)).xyz;
        reflectionUV=textureMatrix*vec4(position,1.0);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);
      }`,
    fragmentShader:`
      uniform sampler2D tDiffuse;
      uniform sampler2D waves;
      uniform float clock;
      uniform float planarReflection;
      uniform vec2 dims;
      uniform vec3 sunRay;
      varying vec2 waterUV;
      varying vec3 worldPoint;
      varying vec4 reflectionUV;
      void main(){
        vec2 metres=waterUV*dims;
        vec2 a=texture2D(waves,metres*.22+vec2(clock*.035,-clock*.025)).rg-.5;
        vec2 b=texture2D(waves,metres.yx*.34+vec2(-clock*.027,clock*.021)).rg-.5;
        vec2 perturb=a*.58+b*.41;
        vec3 normal=normalize(vec3(perturb.x,1.0,perturb.y));
        vec3 viewRay=normalize(cameraPosition-worldPoint);
        float facing=max(0.0,dot(normal,viewRay));
        float fresnel=.021+.979*pow(1.0-facing,5.0);
        vec2 edges=min(metres,dims-metres);
        float depth=smoothstep(.02,1.0,min(edges.x,edges.y));
        vec3 attenuation=mix(vec3(.095,.35,.32),vec3(.012,.142,.145),depth);
        float streak=sin(13.0*metres.x+sin(8.4*metres.y+clock*.43))*sin(12.7*metres.y+.7*cos(9.0*metres.x-clock*.36));
        attenuation+=vec3(.028,.051,.044)*pow(max(0.0,streak),9.0)*(1.0-depth*.65);
        float waterOpacity=mix(.25,.52,depth);
        float reflectedWeight=min(.89,fresnel*planarReflection);
        vec2 projected=reflectionUV.xy/max(.0001,reflectionUV.w)+perturb*.038;
        vec3 reflected=texture2D(tDiffuse,clamp(projected,vec2(.003),vec2(.997))).rgb;
        float sparkle=pow(max(0.0,dot(reflect(-sunRay,normal),viewRay)),115.0)*.42;
        float opacity=waterOpacity+reflectedWeight*(1.0-waterOpacity);
        vec3 rgb=mix(attenuation*waterOpacity,reflected,reflectedWeight)/max(.10,opacity)+sparkle;
        gl_FragColor=vec4(rgb,opacity);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`
  };
  const water=new Reflector(new T.PlaneGeometry(width,depth),{
    shader,textureWidth:resolution,textureHeight:Math.round(resolution*.68),multisample:0,clipBias:.001
  });
  water.material.uniforms.waves.value=cycles;
  water.material.transparent=true;
  water.material.depthWrite=false;
  water.renderOrder=3;
  const reflect=water.onBeforeRender;
  water.onBeforeRender=function(...args){
    if(water.material.uniforms.planarReflection.value&&water.userData.refreshReflection)reflect.apply(water,args);
  };
  return water;
}
