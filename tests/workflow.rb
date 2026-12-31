#
# Licensed to the Apache Software Foundation (ASF) under one
# or more contributor license agreements.  See the NOTICE file
# distributed with this work for additional information
# regarding copyright ownership.  The ASF licenses this file
# to you under the Apache License, Version 2.0 (the
# "License"); you may not use this file except in compliance
# with the License.  You may obtain a copy of the License at
#
#       https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing,
# software distributed under the License is distributed on an
# "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
# KIND, either express or implied.  See the License for the
# specific language governing permissions and limitations
# under the License.

# Exercise the actual Actions shell steps without GitHub, Docker or network access.
require 'yaml'
require 'tmpdir'
require 'open3'

workflow = YAML.load_file(File.expand_path('../.github/workflows/verify.yml', __dir__))
events = workflow['on'] || workflow[true] # YAML 1.1 boolean
abort unless events.keys.sort == %w[schedule workflow_dispatch]
abort unless workflow['permissions'] == { 'contents' => 'read' }
resolve, verify = workflow['jobs'].values_at('resolve', 'verify')
abort unless [resolve, verify].all? { |job| job['if'].include?('default_branch') }
abort unless verify['strategy']['fail-fast'] == false
abort unless verify['strategy']['matrix'] == { 'source' => %w[pinned main], 'scope' => %w[core viewer] }
checkout, build, summary, upload = verify['steps']
abort unless checkout['with'] == { 'ref' => '${{ github.sha }}', 'persist-credentials' => false }
abort unless [summary, upload].all? { |step| step['if'] == 'always()' }
abort unless %w[matrix.source matrix.scope github.run_attempt].all? { |key| upload['with']['name'].include?(key) }
abort unless upload['with']['path'] == '${{ runner.temp }}/verification.log'

def run(step, success)
  stdout, stderr, status = Open3.capture3('bash', '-eo', 'pipefail', '-c', step.fetch('run'))
  abort "Unexpected result for #{step['name']}\n#{stdout}#{stderr}" unless status.success? == success
end

Dir.mktmpdir do |tmp|
  Dir.chdir(tmp) do
    ENV.update('PATH' => "#{tmp}:#{ENV['PATH']}", 'RUNNER_TEMP' => tmp, 'GITHUB_SHA' => 'a' * 40,
               'GITHUB_OUTPUT' => 'outputs', 'GITHUB_STEP_SUMMARY' => 'summary', 'STARTED' => Time.now.to_i.to_s)
    File.write('git', "#!/bin/bash\ncase \$1 in\nls-remote) echo #{'b' * 40};;\nrev-parse) echo #{'c' * 40};;\n*) exit 1;;\nesac\n")
    File.write('build.sh', <<~'SH')
      #!/bin/bash
      echo "$*" > arguments
      echo "Workspace $GITHUB_SHA scope $SCOPE core $*"
      if [[ $2 == --viewer ]]; then echo "Verification failed" >&2; exit 42; fi
      echo "[INFO] BUILD SUCCESS"
    SH
    File.chmod(0755, 'git', 'build.sh')
    run(resolve['steps'].first, true)
    ENV['MAIN_SHA'] = File.read('outputs').strip.split('=').last
    %w[pinned main].product(%w[viewer core]).each do |source, scope|
      ok = scope == 'core'
      ENV.update('SCOPE' => scope, 'SOURCE' => source, 'OUTCOME' => ok ? 'success' : 'failure')
      run(build, ok)
      sha = (source == 'main' ? 'b' : 'c') * 40
      args = ok ? 'verify' : 'verify --viewer'
      abort unless File.read('arguments').strip == "#{args} --core #{sha}"
      File.write('summary', '')
      run(summary, true)
      evidence = ok ? 'BUILD SUCCESS' : 'Verification failed'
      abort unless %w[summary verification.log].all? { |f| File.read(f).include?(evidence) && File.read(f).include?(sha) }
    end
    ENV['MAIN_SHA'] = ''
    run(build, false)
    ENV['SOURCE'] = 'pinned'
    run(build, true)
  end
end
puts 'Workspace workflow checks passed'
